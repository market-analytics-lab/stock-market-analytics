"""C04 matched, no-flow, event-level diagnostics. No portfolio ranking."""
from bisect import bisect_right
from collections import Counter
from datetime import date,datetime
from decimal import Decimal as D
from statistics import median
import csv
import json
from tsp_research.catalog import prices,ROOT,digest
from tsp_research.cli import check
from tsp_research.development import START,STOP,sessions
from tsp_research.payroll import holidays
from tsp_research.policy import frames,ET,C,G
from tsp_research.tactical import replay

PRICE_ONLY='2006-11-10'


def load(spx,private):
    raw=private.read_bytes()
    data,_=prices(raw)
    if max(data)!=STOP or min(data)!='2003-05-31':
        raise ValueError('wrong clip')
    with spx.open() as f:
        tape=[(s,D(v)) for s,v in csv.reader(f) if s>='2004']
    exchange=list(sessions())
    if [s for s,_ in tape]!=exchange:
        raise ValueError('exchange mismatch')
    releases=[(s,datetime.fromisoformat(s+'T20:00').replace(tzinfo=ET),v) for s,v in tape]
    fs={f.day:f for f in frames(exchange+['2011-01-03'],releases,STOP) if f.day>START}
    nav={s:{C:v[C],G:v[G]} for s,v in data.items() if s>=START}
    expected=[START]+[s for s in fs if s==PRICE_ONLY or date.fromisoformat(s) not in holidays(int(s[:4]))]
    if list(nav)!=expected:
        raise ValueError('unknown pricing gap')
    ends={s[:4]:s for s in nav}
    refs=[]
    with (ROOT/'phase3/references.csv').open() as f:
        for r in csv.DictReader(f):
            y=r['period']
            if len(y)==4 and '2006'<=y<='2010':
                for k in (C,G):
                    if not check(nav[ends[str(int(y)-1)]][k],nav[ends[y]][k],D(r[k])):
                        raise ValueError('annual cross-check')
                    refs.append([y,k,r['source']])
    if len(refs)!=10:
        raise ValueError('missing references')
    meta=dict(nav_hash=digest(raw),spx_hash=digest(spx.read_bytes()),clip_rows=len(data),
              opening=START,end=STOP,pricing_after_open=len(nav)-1,exchange=len(fs),
              exchange_only=sorted(set(fs)-set(nav)),weekly=sum(f.weekly for f in fs.values()),
              annual_checks=refs,first_weekday=next(s for s in data if s>'2003-05-31'))
    return nav,fs,meta


def forward(days,nav,i,kind):
    if kind not in ('exit','return'):
        raise ValueError('unknown kind')
    out=dict(first=days[i+1] if i+1<len(days) else None,end=None,success=None)
    if i+63>=len(days):
        return out
    base=nav[days[i]]
    path=days[i+1:i+64]
    low=min(nav[s][C] for s in path)
    c,g=[nav[path[-1]][k]/base[k]-1 for k in (C,G)]
    loss=low*10<=base[C]*9
    return dict(first=path[0],end=path[-1],c=c,g=g,spread=c-g,worst=min(D(0),low/base[C]-1),
                loss10=loss,success=loss if kind=='exit' else c>g)


def posted(result):
    orders={o.at:o for o in result['orders']}
    state=80
    out=[]
    audit=[]
    for e in result['events']:
        o=orders[e['requested']]
        day=e['day']
        if not o.known[:10]<o.at[:10]<=day or PRICE_ONLY in (o.at[:10],day):
            raise ValueError('unsupported clock')
        target=o.weights[C]
        kind=None
        if e['status']=='posted' and target!=state:
            if target==40:
                kind='exit'
            elif state==40:
                kind='return'
            state=target
        line=dict(observation=o.known[:10],signal=o.known,request=o.at,fill=day,
                  target=target,status=e['status'],kind=kind)
        audit.append(line)
        if kind:
            out.append(line.copy())
    return out,audit


def clusters(intervals):
    groups=[]
    for a,b in sorted(intervals):
        if not groups or a>groups[-1][1]:
            groups.append([a,b])
        else:
            groups[-1][1]=max(b,groups[-1][1])
    return groups


def whip(i,j,n):
    if j is not None and j-i<=21:
        return True
    return False if i+21<n else None


def spell(days,nav,marks,i,j):
    start=days[i]
    path=days[i:(j+1 if j is not None else len(days))]
    low=min(path,key=lambda s:nav[s][C])
    peak=max(nav[d][C] for d in days[:i+1])
    recovery=next((d for d in days[i:] if nav[d][C]>=peak),None)
    out=dict(start=start,restored=None if j is None else path[-1],trough=low,recovered=recovery,
             days=(date.fromisoformat(path[-1])-date.fromisoformat(start)).days,
             sessions=len(path)-1,mean_C=sum(marks[d][1] for d in path[:-1])/(len(path)-1)
             if len(path)>1 else None)
    if j is None:
        return out
    end=path[-1]
    def p(a,b):
        return marks[b][0]/marks[a][0]-1
    def c(a,b):
        return nav[b][C]/nav[a][C]-1
    w=marks[days[i-1]][1] if i else D('.8')
    # Shadow retains pre-fill exposure, including overnight drift to fill.
    if i:
        prev=nav[days[i-1]]
        ec=w*nav[start][C]/prev[C]
        w=ec/(ec+(1-w)*nav[start][G]/prev[G])
    g=nav[end][G]/nav[start][G]-1
    shadow=w*c(start,end)+(1-w)*g
    diff=p(start,end)-shadow
    rebound=c(low,end)
    return dict(**out,c=c(start,end),g=g,actual=p(start,end),shadow=shadow,net=diff,
                avoided=max(diff,0),missed=max(-diff,0),low_c=c(start,low),
                cushion=p(start,low)-c(start,low),rebound=rebound,actual_rebound=p(low,end),
                missed_rebound=rebound-p(low,end),participation=p(low,end)/rebound if rebound else None,
                recovered_by_return=bool(recovery and recovery<=end))


def reference(fs,days,nav,audit):
    # Count already posted trades only. Reference decision uses prior state.
    by_day={e['fill']:e for e in audit if e['status']=='posted'}
    counts=Counter()
    state=80
    rows=[]
    changed={e['observation'] for e in audit if e['kind']}
    for day in sorted(set(fs) | set(days)):
        f=fs.get(day)
        if day in by_day:
            state=by_day[day]['target']
            counts[day[:7]]+=1
        if not f or not f.weekly or state==80:
            continue
        j=bisect_right(days,day)
        if j==len(days):
            rows.append(dict(day=day,kind='exit' if state==100 else 'return',status='no fill'))
            continue
        if days[j]==PRICE_ONLY:
            raise ValueError('pricing-only request')
        kind='exit' if state==100 else 'return'
        if days[j]>='2008-05-01' and counts[days[j][:7]]>=2 and kind=='return':
            rows.append(dict(day=day,kind=kind,status='restricted'))
            continue
        fwd=forward(days,nav,j,kind)
        rows.append(dict(day=day,kind=kind,status='complete' if fwd['end'] else 'censored',
                         switch=day in changed,success=fwd['success']))
    table={}
    for kind in ('exit','return'):
        a=[r for r in rows if r['kind']==kind]
        b=[r for r in a if r['status']=='complete']
        c=[r for r in b if not r['switch']]
        table[kind]=dict(status=dict(Counter(r['status'] for r in a)),all=[sum(r['success'] for r in b),len(b)],
                         no_switch=[sum(r['success'] for r in c),len(c)])
    return table


def gate(n,hits,misses):
    return n>=30 and hits>=20 and misses>=20


def summarize(events,kind):
    a=[e for e in events if e['kind']==kind]
    b=[e for e in a if e['end']]
    groups=clusters([(e['first'],e['end']) for e in b])
    successes=sum(e['success'] for e in b)
    out=dict(n=len(a),complete=len(b),censored=len(a)-len(b),clusters=len(groups),
             successes=successes,whipsaws=sum(e['whipsaw'] is True for e in a),
             whipsaw_unknown=sum(e['whipsaw'] is None for e in a),
             inference=False,minimum_counts_met=gate(len(groups),successes,len(b)-successes))
    for k in ('c','g','spread','worst'):
        if b:
            v=[e[k] for e in b]
            out[k]=[min(v),median(v),max(v)]
    return out


def study(nav,fs):
    days=list(nav)
    result=replay('P1',fs,nav,days,D(100),[])
    if result['issues'] or any(r['flow'] for r in result['daily'] if 'flow' in r):
        raise ValueError('unexpected issue or cash flow')
    events,audit=posted(result)
    marks={r['day']:(r['balance'],r['weight']/100) for r in result['trace'] if r['day'] in nav}
    spells=[]
    for k,e in enumerate(events):
        i=days.index(e['fill'])
        j=days.index(events[k+1]['fill']) if k+1<len(events) else None
        e.update(forward(days,nav,i,e['kind']),whipsaw=whip(i,j,len(days)))
        if e['kind']=='exit':
            spells.append(spell(days,nav,marks,i,j))
    complete=[s for s in spells if s['restored']]
    net=[s['net'] for s in complete]
    total=sum(map(abs,net))
    parents=[]
    for s in spells:
        ends=[e['end'] or STOP for e in events if e['fill'] in (s['start'],s['restored'])]
        parents.append((s['start'],max(ends) if s['restored'] else STOP))
    return dict(events=events,orders=audit,spells=spells,ledger=result['ledger_hash'],
                requests=len(result['orders']),unfilled=len(result['orders'])-len(audit),
                end_queue=len(result['trace'][-1]['queue']),reference=reference(fs,days,nav,audit),
                joint=clusters([(e['first'],e['end']) for e in events if e['end']]),
                parent_clusters=clusters(parents),exit=summarize(events,'exit'),
                reentry=summarize(events,'return'),concentration=max(map(abs,net))/total if total else None,
                drop_one=[sum(net)-v for v in net],
                unavailable={k:dict(status='unavailable',holm_placeholder=1) for k in
                ['exit_phase','exit_calibrated','exit_joint','return_phase','return_calibrated','return_joint']})
