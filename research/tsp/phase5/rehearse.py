"""Synthetic only. Generates all prices internally and accepts no input data."""
from datetime import datetime,date,timedelta
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import json, math
import numpy as np
from admission import calendar, check
from registry import CENTERS,REF
from tsp_research.policy import frames,ET,ARMS,mix
from tsp_research.passive import simulate,BASE,MIX,resets,compare,C,G
from tsp_research.tactical import replay
from tsp_research.payroll import payroll,holidays
from tsp_research.evaluation import (monthly,metrics,paired,bootstrap,concentration,
                                     holm,gate,rolling,cohorts)

OPEN='2010-12-31'
CAPITAL=10000
SALARY=20000
L='L 2040'
# Calendar dates exercise legal boundaries. No real historical prices or CPI.
def fixture():
    market=list(dict(calendar()))
    d=date(2009,12,1)
    warm=[]
    while str(d)<=OPEN:
        if d.weekday()<5:
            warm.append(str(d))
        d+=timedelta(days=1)
    days=[OPEN]+[s for s in market if date.fromisoformat(s) not in holidays(int(s[:4]))
                 and s not in ('2022-05-27','2022-05-31')]
    nav={}
    def fake(i):
        return round(100+i*.002-13*(1-math.cos(i*2*math.pi/310)),5)
    for i,s in enumerate(days):
        nav[s]={G:D(100000+i)/1000,C:D(str(fake(i))),L:D(100+i%7),'L 2065':D(10+i%3)}
    obs=[(s,datetime.fromisoformat(s+'T18:00').replace(tzinfo=ET),str(fake(i)))
         for i,s in enumerate(warm+market)]
    def signals(data):
        return {x.day:x for x in frames(warm+market+['2026-12-01'],data,market[-1]) if x.day>OPEN}
    regular=signals(obs)
    late=signals([(s,None if s=='2012-02-29' else t,v) for s,t,v in obs])
    check(late['2012-02-29'].high is None,'missing release')
    return days,nav,regular,late


def ends(days):
    return [a for a,b in zip(days,days[1:]) if a[:7]!=b[:7]]+[days[-1]]


def episode_months(arm,r,months):
    """Activated intervals. Month labels can overlap, never duplicate primary scores."""
    indices={s[:7]:i for i,s in enumerate(months[1:])}
    paid={x['day'] for x in r['daily'] if x.get('flow')}
    active=False
    episodes=[]
    for x in r['trace'][1:]:
        i=indices[x['day'][:7]]
        if arm=='P1':
            for status,_,target in x['actions']:
                if status=='posted':
                    if target==40 and not active:
                        episodes.append(set())
                    active=target==40
        elif arm=='P2':
            if not x['state']['episode']:
                active=False
            if any(a=='posted' and p>80 for a,_,p in x['actions']) and not active:
                active=True
                episodes.append(set())
        else:
            if x['route']==80:
                active=False
            elif x['day'] in paid and not active:
                active=True
                episodes.append(set())
        if active:
            episodes[-1].add(i)
    return episodes


def reboot(days,nav,tape,pay,arm,ref,a,b):
    ds=[d for d in days if a<=d<=b]
    p=[x for x in pay if a<x['pay']<=b]
    check(not any(x['pay']<=a and (not x['post'] or x['post']>a) for x in pay),'opening cash')
    t=replay(arm,tape,nav,ds,CAPITAL,p)
    u=simulate(nav,ds,CAPITAL,BASE[ref],p,resets(ds,BASE[ref]) if ref in MIX else [])
    compare([t,u])
    check(t['daily'][0]['count']==0 and t['trace'][0]['weight']==80,'fresh')
    check(not t['issues'],'unusable restart')
    return float(t['balance']-u['balance'])


def main():
    days,nav,tape,late=fixture()
    months=ends(days)
    check(len(months)==192 and months[108][:7]=='2019-12','split')
    cpi={s:100+i*.001 for i,s in enumerate(days)}
    def salary(**opt):
        return payroll('2011-01-01',days[-1],days,SALARY,**opt)
    pay=salary()
    def passive(k,ds,ps,lag=0,rev=False):
        w=BASE[k]
        return simulate(nav,ds,CAPITAL,w,ps,resets(ds,w) if k in MIX else [],
                        lag=lag,deposits_first=rev)
    logs=[monthly(passive(k,days,[]),months)[0] for k in ['B100','BG']]
    output=dict(scope='INVENTED PRICES ONLY. Engineering diagnostics, no investment inference.',
                monthly_pairs=191,synthetic_paychecks=len(pay),runs={},episodes={},bootstrap={})
    prim={}
    lag_scores={}
    for scenario,ps,opts in [
            ('base',pay,{}),('no_flow',[],{}),('lag1',pay,dict(lag=1)),
            ('lag3',pay,dict(lag=3)),('reverse',pay,dict(deposits_first=True)),
            ('blackout',salary(reopen='2022-06-06'),dict(reopen='2022-06-06')),
            ('miss',pay,dict(miss='2011-02-01')),('release',pay,{}),
            ('alternate',salary(anchor='2011-01-14'),{}),
            ('deposit1',salary(delay=1),{}),('deposit3',salary(delay=3),{})]:
        full=scenario in ('base','no_flow')
        targets=ARMS if full else CENTERS
        refs={k:passive(k,days,ps,opts.get('lag',0),opts.get('deposits_first',False))
              for k in (BASE if full else set(REF.values()))}
        summary={}
        for arm in targets:
            r=replay(arm,late if scenario=='release' else tape,nav,days,CAPITAL,ps,**opts)
            b=refs[REF.get(arm.split('-')[0],'B80')]
            compare([r,*refs.values()])
            check(not r['issues'],'quarantine '+scenario+' '+arm)
            z=paired(r,b,months)
            check(z['matched']==191,'pair count')
            if scenario=='no_flow' and arm=='P3':
                check(r['balance']==b['balance'],'no flow')
            summary[arm]=dict(requests=len(r['orders']),ledger=r['ledger_hash'])
            if scenario=='lag1' and arm in CENTERS[1:]:
                lag_scores[arm]=z['R' if arm=='P1' else 'W'].mean()
            if scenario!='base' or arm not in CENTERS:
                continue
            m=metrics(r,months,nav,*logs,cpi)
            bm=metrics(b,months,nav,*logs,cpi)
            # Independent ratio and peak checks at the segment boundary.
            unit=[float(x['unit']) for x in r['daily'] if 'unit' in x]
            check(abs(unit[-1]-1-r['twr'])<1e-9,'unit')
            check(abs(m['max_dd']-r['drawdown'])<1e-10,'depth')
            if arm=='P3':
                check(len(cohorts(r,nav))==sum(bool(p['post']) for p in ps),'lots')
            for bp in (5,10):
                check(metrics(r,months,nav,*logs,cpi,bp)['cost_overlay']<=m['cost_overlay']+.001,'cost')
            if arm in CENTERS[1:]:
                eps=episode_months(arm,r,months)
                output['episodes'][arm]=len(eps)
                prim[arm]=(z,eps,m,bm)
        output['runs'][scenario]=summary
    ds=[s for s in days if s>='2020-07-01']
    launch=[x for x in pay if x['pay']>ds[0]]
    compare([simulate(nav,ds,CAPITAL,{k:100},launch) for k in ('L 2065',C,L)])
    output['paired_launch_controls']=3
    # Independently reboot the three primary pairs at each supported horizon.
    for arm in CENTERS[1:]:
        for n in (60,120,180):
            reboot(days,nav,tape,pay,arm,REF[arm],months[-1-n],months[-1])
    output['fresh_tactical_pairs']=9
    # Exhaustive rolling-index check with freshly initialized flat monthly accounts.
    flat={s:{C:D(10),G:D(10)} for s in months}
    def restart(a,b):
        win=[s for s in months if a<=s<=b]
        x,y=[simulate(flat,win,100,{k:100}) for k in (C,G)]
        compare([x,y])
        return float(x['balance']-y['balance'])
    windows=rolling(months,restart)
    check([v['count'] for v in windows.values()]==[132,72,12,0,0],'window counts')
    check(all('quantiles' not in v for v in windows.values()),'forbidden median')
    output['flat_pairs']=sum(v['count'] for v in windows.values())
    scores=np.column_stack([prim[k][0][m] for k,m in
                             [('P1','R'),('P2','W'),('P3','W'),('P1','W')]])
    with TemporaryDirectory() as tmp:
        for n in (12,6,24):
            folder=Path(tmp)/str(n)
            v=bootstrap(scores,n,folder)
            files=list(folder.glob('*.json'))
            check(len(files)==40,'batches')
            # Independent scalar replay of the first joint draw.
            rng=np.random.Generator(np.random.PCG64(20261212))
            idx=rng.integers(len(scores),size=(250,len(scores)))
            starts=rng.random(idx.shape)
            sample=[]
            for j in range(len(scores)):
                k=idx[0,j] if j==0 or starts[0,j]<1/n else (k+1)%len(scores)
                sample.append(scores[k])
            from hashlib import sha256
            for j in range(1,len(scores)):
                keep=starts[:,j]>=1/n
                idx[keep,j]=(idx[keep,j-1]+1)%len(scores)
            acc=scores[idx].mean(axis=1)
            check(np.allclose(acc[0],np.mean(sample,axis=0)),'scalar draw')
            check(sha256(acc.tobytes()).hexdigest()==json.loads((folder/'250.json').read_text())['accumulator'],'first batch')
            output['bootstrap'][n]=v
    v=output['bootstrap'][12]
    corrected=holm(dict(zip(prim,v['p'])))
    output['checks']={}
    for i,(arm,(z,eps,m,bm)) in enumerate(prim.items()):
        score=scores[:,i]
        c=concentration(score,eps)
        decision=gate(arm,m,bm,adjusted=corrected[arm],effect=score.mean(),
              upper=v['ci'][1][i],floor=v['floor'],months=len(score),episodes=len(eps),
              fragile=c['fragile'],late=score[108:].mean(),delay=lag_scores[arm],
              block6=output['bootstrap'][6]['ci'][0][i],block24=output['bootstrap'][24]['ci'][0][i],
              clean=False,real_median=None,activated=bool(eps))
        check(not decision['advance'] and 'clean' in decision['failed'],'hold')
        output['checks'][arm]=decision
    print(json.dumps(output,sort_keys=True,indent=2))

if __name__=='__main__':
    main()
