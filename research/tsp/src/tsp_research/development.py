"""Only development dates. No user-selectable evaluation endpoint."""
from datetime import date, datetime, timedelta
from collections import Counter
from decimal import Decimal as D
import json, subprocess, sys
from .crosscheck import oracle, validate
from .catalog import REPO, ROOT, digest
from .policy import frames, ARMS, ET
from .tactical import replay
from .passive import BASE, MIX, compare, resets, simulate
from .payroll import holidays, payroll
from .reconcile import history
from .ledger import fingerprint

START='2005-12-30'
STOP='2010-12-31'


def sessions():
    # Independently generate the warm-up and development exchange calendar.
    closed={date.fromisoformat(s) for s in ('2004-04-09','2004-06-11','2005-03-25',
            '2006-04-14','2007-01-02','2007-04-06','2008-03-21','2009-04-10','2010-04-02')}
    for y in range(2004,2011):
        closed.update(d for d in holidays(y) if d.month!=10 and not
                      (d.month==11 and 10<=d.day<=12) and d.year==y)
    day=date(2004,1,1)
    while str(day)<=STOP:
        if day.weekday()<5 and day not in closed:
            yield str(day)
        day+=timedelta(days=1)


def load():
    for name in ('spx-long-ohlc.js','spx-timing-indicators.js'):
        raw=(REPO/name).read_bytes()
        if name+' '+digest(raw) not in (ROOT/'phase1/snapshot.txt').read_text():
            raise ValueError('Unpinned '+name)
        if 'ohlc' in name:
            # Cut at boundary before decoding numerical bars.
            prefix=raw.split(b'"daily":[',1)[1].split(b',["2011-',1)[0]
            bars=json.loads(b'['+prefix+b']',parse_float=D)
    prices={b[0]:D(b[4]) for b in bars}
    if (len(prices)!=len(bars) or list(prices)!=sorted(prices) or min(prices)!='1957-03-04'
            or max(prices)!=STOP or [s for s in prices if s>='2004']!=list(sessions())):
        raise ValueError('Calendar mismatch')
    # Calendar-only sentinel. No future market observation.
    calendar=list(prices)+['2011-01-03']
    releases=[(s,datetime.fromisoformat(s+'T20:00').replace(tzinfo=ET),v)
              for s,v in prices.items()]
    tape={f.day:f for f in frames(calendar,releases,STOP)}
    rows=[dict(time=s,close=float(v)) for s,v in prices.items()]
    tables=json.loads(subprocess.check_output(['node','research/tsp/phase4/parity.cjs'],
                      input=json.dumps(rows).encode(),cwd=REPO))
    parity={}
    for n,table in zip((35,39,43),tables,strict=True):
        eligible={s:f for s,f in tape.items() if s>START and f.weekly}
        js={r['date']:r for r in table if r['date']>START}
        if js.keys()!=eligible.keys():
            raise ValueError('Missing JS date')
        errors=[abs(float(sum(f.weeks[-n:])/n)-js[s]['ma']) for s,f in eligible.items()]
        if max(errors)>1e-8 or any((f.trend(n,True)<0)!=js[s]['below'] for s,f in eligible.items()):
            raise ValueError('Fabian mismatch')
        parity[n]=dict(weeks=len(js),max_error=max(errors))
    return {s:f for s,f in tape.items() if s>START},parity,oracle(prices,START)


def run(path,config):
    signals,parity,reference=load()
    nav={s:v for s,v in history(path).items() if START<=s<=STOP}
    days=list(nav)
    expected=[s for s in signals if s=='2006-11-10' or date.fromisoformat(s) not in holidays(int(s[:4]))]
    if days!=[START]+expected:
        raise ValueError('TSP calendar mismatch')
    salary=D(config['salary'])
    initial=D(config['initial'])
    if salary!=initial*2 or config['rate']!=10:
        raise ValueError('Scenario mismatch')
    pay=payroll('2006-01-01',STOP,days,salary)
    report=dict(scope='conditional operational tests only',end=STOP,parity=parity,
                navs=len(days),spx=len(signals),checks=len(pay),cases={},
                months=sum(f.monthly for f in signals.values()),
                short_weeks=sum(f.weekly and date.fromisoformat(s).weekday()!=4 for s,f in signals.items()))
    centers=['B10','P1','P2','P3']
    for case,arms,opts in [('base',ARMS,{}),('noflow',centers,{}),('lag1',centers,dict(lag=1)),
                           ('lag3',centers,dict(lag=3)),('reverse',centers,dict(deposits_first=True)),
                           ('miss',centers,dict(miss='2006-02-01'))]:
        cash=[] if case=='noflow' else pay
        refs={k:simulate(nav,days,initial,w,cash,resets(days,w) if k in MIX else [],
                         lag=opts.get('lag',0),deposits_first=opts.get('deposits_first',False))
              for k,w in BASE.items() if case=='base' or k in ('B80','B80-flow')}
        report['cases'][case]={}
        def flows(r):
            return fingerprint([(x['day'],x['flow'],x['posted']) for x in r['daily'] if 'flow' in x])
        expected_hash=flows(refs['B80'])
        for arm in arms:
            r=replay(arm,signals,nav,days,initial,cash,**opts)
            compare([*refs.values(),r])
            if flows(r)!=expected_hash or (case=='noflow' and arm=='P3' and
                   r['balance']!=refs['B80-flow']['balance']):
                raise ArithmeticError('Unmatched')
            if case=='base':
                validate(arm,r,signals,reference,days,nav,refs)
            actions=Counter(a for x in r['trace'] for a,_,_ in x['actions'])
            report['cases'][case][arm]=dict(actions=dict(actions),issues=r['issues'],
                open_intents=len(r['trace'][-1]['queue']),matched=True)
    return report


if __name__=='__main__':
    with open(sys.argv[2]) as f:
        print(json.dumps(run(sys.argv[1],json.load(f)),indent=2,sort_keys=True))
