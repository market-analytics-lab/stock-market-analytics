"""Offline measurement primitives. No market loader or policy selection."""
from datetime import date
from math import log, sqrt
from statistics import NormalDist
from pathlib import Path
import json
import numpy as np
from .catalog import digest, REPO
from .passive import compare, C, G
from .ledger import fingerprint


def underwater(unit):
    x=np.asarray(unit,float)
    if not x.size or not np.isfinite(x).all() or min(x)<=0:
        raise ValueError('Bad units')
    return 1-x/np.maximum.accumulate(x)


def ratio(x,y):
    return float(x/y) if y else None


def monthly(r, ends):
    """Explicit complete month ends including opening date. Refuse interior gaps."""
    rows=[x for x in r['daily'] if 'unit' in x]
    dates=[x['day'] for x in rows]
    observed=[a for a,b in zip(dates,dates[1:]) if a[:7]!=b[:7]]+[dates[-1]]
    keys=[int(s[:4])*12+int(s[5:7]) for s in ends]
    if len(keys)<2 or observed!=ends or any(np.diff(keys)!=1):
        raise ValueError('Require complete common months')
    index={x['day']:x['unit'] for x in rows}
    unit=np.array([float(index[k]) for k in ends])
    return np.diff(np.log(unit)),underwater(unit)[1:]


def flows(r):
    return [(x['day'],str(x['flow']),x['posted']) for x in r['daily'] if 'unit' in x]


def paired(a,b,ends):
    if a.get('issues') or b.get('issues'):
        raise ValueError('Quarantined execution')
    compare([a,b])
    if flows(a)!=flows(b):
        raise ValueError('Realized deposits differ')
    x,d=monthly(a,ends)
    y,e=monthly(b,ends)
    return dict(R=e**2-d**2,W=12*(x-y),matched=len(x),omitted=0,
                hash=fingerprint(flows(a)),wealth=float(a['balance']-b['balance']))


def metrics(r,ends,nav,c_log,g_log,cpi=None,bps=0):
    if r.get('issues') or bps not in (0,5,10):
        raise ValueError('Unusable path or cost')
    logs,dd=monthly(r,ends)
    c,g=np.asarray(c_log),np.asarray(g_log)
    if c.shape!=logs.shape or g.shape!=logs.shape or not np.isfinite([c,g]).all():
        raise ValueError('Unmatched controls')
    rows=[x for x in r['daily'] if 'unit' in x]
    u=[float(x['unit']) for x in rows]
    depths=underwater(u)
    spells=[]
    peak=0
    weights=[]
    in_g=0
    transfers=0
    turnover=switched=0.
    # One-way account-level C/G turnover; strip external deposits at active mix.
    adjusted=float(r['initial'])
    for i,x in enumerate(rows):
        s=x['day']
        if depths[i]==0:
            if i-peak>1:
                spells.append((peak,i,False))
            peak=i
        if i==len(rows)-1 and depths[i]>0:
            spells.append((peak,i,True))
        def value(row,k):
            return sum(b.get(k,0) for b in row['shares'].values())*nav[s].get(k,0)
        weights.append(float(value(x,C)/x['balance']))
        in_g+=int(value(x,G)>0)
        if i:
            old=rows[i-1]
            delta=sum(abs(value(x,k)-value(old,k)-x['flow']*x['route'].get(k,0)/100)
                      for k in nav[s])/2
            if delta>1e-14:
                switched+=float(delta)
                turnover+=float(delta/x['prior_mark'])
                transfers+=1
            adjusted=adjusted*u[i]/u[i-1]+float(x['flow'])
            adjusted*=1-bps/10000*float(delta/x['balance'])
    excess=np.expm1(logs)-np.expm1(g)
    downside=np.sqrt(np.mean(np.minimum(excess,0)**2))
    good=c>0
    prior_c=underwater(np.exp(np.r_[0,c.cumsum()]))[:-1]
    rebound=good & (prior_c>0)
    years={}
    for day,x in zip(ends[1:],logs):
        years.setdefault(day[:4],[]).append(x)
    real=None
    if cpi is not None:
        def deflate(s,v):
            level=float(cpi[s])
            if not 0<level<float('inf'):
                raise ValueError('CPI')
            return float(v)*float(cpi[ends[0]])/level
        wealth=deflate(ends[-1],r['balance'])
        paid=sum(deflate(x['day'],x['flow']) for x in rows if x['flow'])
        real=dict(wealth=wealth,contributions=paid,gain=wealth-paid-float(r['initial']))
    status=[e for x in r['daily'] for e in x['requests']]
    return dict(balance=float(r['balance']),real=real,net=float(r['contributions']),
                match=float(r['match']),missed=sum(float(p.get('missed',0)) for x in r['daily'] for p in x['pay']),
                twr=r['twr'],cagr=r['cagr'],xirr=r['xirr'],max_dd=max(depths),
                msd=np.mean(dd**2),spells=spells,longest=max((b-a for a,b,_ in spells),default=0),
                sharpe=ratio(sqrt(12)*excess.mean(),excess.std(ddof=1)) if len(c)>1 else None,
                sortino=ratio(sqrt(12)*excess.mean(),downside),downside=downside,
                calmar=ratio(r['cagr'],max(depths)),volatility=np.expm1(logs).std(ddof=1)*sqrt(12) if len(c)>1 else None,
                worst_year=min((np.expm1(sum(v)) for v in years.values() if len(v)==12),default=None),
                c_weight=float(np.mean(weights)),g_fraction=in_g/len(rows),
                exposure_days=len(rows),turnover=turnover,switched=switched,transfers=transfers,
                requests=sum('request' in a for a in status),
                rejected=sum(a['status'] in ('restricted','mail-only','conflict','blackout','blackout-review','insufficient') for a in status),
                delayed=sum(bool(a.get('post') and a['post']>a['request']['at'][:10]) for a in status),
                upside=ratio(logs[good].sum(),c[good].sum()),
                missed_upside=float((c-logs)[good].sum()),
                rebound=ratio(logs[rebound].sum(),c[rebound].sum()),
                rebound_months=[(ends[i+1],float(c[i]-logs[i])) for i in np.flatnonzero(rebound)],
                cost_overlay=adjusted)


def rolling(ends,restart):
    """restart must run a fresh matched pair and return real terminal difference."""
    out={}
    for years in (5,10,15,20,30):
        n=years*12
        a=[restart(ends[i],ends[i+n]) for i in range(len(ends)-n)]
        if any(x is None for x in a):
            raise ValueError('Incomplete real series')
        d=(len(ends)-1)//n
        out[years]=dict(count=len(a),disjoint=d,low=min(a,default=None),high=max(a,default=None))
        if d>=5:
            out[years].update(quantiles=np.percentile(a,[10,50,90]).tolist(),
                              win=float(np.mean(np.array(a)>0)))
    return out


def holm(p):
    keys=('P1','P2','P3')
    out={}
    worst=0.
    for i,k in enumerate(sorted(keys,key=lambda k:p.get(k,1))):
        v=p.get(k,1)
        if not 0<=v<=1:
            raise ValueError('Invalid probability')
        worst=max(worst,(3-i)*v)
        out[k]=min(worst,1.)
    return out


def bootstrap(scores,block,folder):
    """Columns P1 R, P2 W, P3 W, P1 W floor. Requires aligned finite rows."""
    a=np.asarray(scores,dtype=float)
    if block not in (6,12,24) or a.ndim!=2 or a.shape[1]!=4 or len(a)<2 or not np.isfinite(a).all():
        raise ValueError('Score matrix')
    folder=Path(folder)
    if folder.resolve().is_relative_to(REPO):
        raise ValueError('Keep draws private')
    folder.mkdir(parents=True,exist_ok=False)
    rng=np.random.Generator(np.random.PCG64(20261212))
    n=len(a)
    draws=np.empty((9999,4))
    for start in range(0,9999,250):
        end=min(start+250,9999)
        idx=rng.integers(n,size=(end-start,n))
        new=rng.random(idx.shape)<1/block
        for j in range(1,n):
            idx[:,j]=np.where(new[:,j],idx[:,j],(idx[:,j-1]+1)%n)
        draws[start:end]=a[idx].mean(axis=1)
        record=dict(block=block,next_draw=end,state=rng.bit_generator.state,
                    input=digest(a.tobytes()),accumulator=digest(draws[:end].tobytes()))
        (folder/f'{end}.json').write_text(json.dumps(record,sort_keys=True))
    mean=a.mean(axis=0)
    raw=(1+np.sum(draws-mean>=mean,axis=0))/10000
    normal=NormalDist()
    return dict(mean=mean.tolist(),p=raw[:3].tolist(),
                ci=np.percentile(draws,[2.5,97.5],axis=0).tolist(),
                floor=float(np.percentile(draws[:,3],1.67)),
                mde=(draws.std(axis=0,ddof=1)*(normal.inv_cdf(1-.05/3)+normal.inv_cdf(.8))).tolist())


def concentration(score,episodes):
    """Each activated episode supplies a nonempty set of zero-based score months."""
    a=np.asarray(score,float)
    if any(not e or min(e)<0 or max(e)>=len(a) for e in episodes):
        raise ValueError('Episode bounds')
    impacts=[a[list(set(e))].sum() for e in episodes]
    residual=[a.sum()-x for x in impacts]
    return dict(count=len(episodes),blocks=len(a)/12,fragile=any(x*a.sum()<0 for x in residual),
                largest=ratio(max(map(abs,impacts),default=0),abs(a.sum())),leave_out=residual)


def gate(arm,a,b,*,adjusted,effect,upper,floor,months,episodes,fragile,
         late,delay,block6,block24,clean,real_median=None,activated=False):
    if arm not in ('P1','P2','P3'):
        raise ValueError('Family')
    checks=dict(power=months>=120 and episodes>=5,stable=not fragile,
                family=adjusted<=.05 and effect>0,late=late>0,delay=delay>0,
                short_block=block6>0,long_block=block24>0,clean=clean)
    if arm=='P1':
        checks.update(depth=b['msd']>0 and a['msd']<=.81*b['msd'],growth=floor>-.005,
                      drawdown=a['max_dd']<=b['max_dd'],
                      capture=a['upside'] is not None and b['upside'] is not None and a['upside']>=.85*b['upside'])
    else:
        checks.update(growth=effect>=.0025,drawdown=a['max_dd']<=b['max_dd']+.05,
                      wealth=a['balance']>b['balance'],real=real_median is not None and real_median>0,
                      activation=activated)
    failed=[k for k,v in checks.items() if not v]
    return dict(failed=failed,adverse=upper<0,advance=not failed and upper>=0)


def cohorts(r,nav):
    """Buy-and-hold deposit lots for P3 and routing controls only."""
    if r['events'] or r.get('issues'):
        raise ValueError('Existing balance moved')
    out=[]
    for x in r['daily']:
        if not x.get('flow'):
            continue
        lots={k:x['flow']*p/100/nav[x['day']][k] for k,p in x['route'].items()}
        value=sum(q*nav[r['end']][k] for k,q in lots.items())
        out.append((x['day'],x['posted'],lots,value))
    return out


def budget_check(a,b):
    """Year-level S1 feasibility screen only. Never change an employee request."""
    def totals(rows):
        return sum(x['employee'] for x in rows)
    def schedule(rows):
        return [(x['pay'],x['basic'],x['post']) for x in rows]
    if not a or not b or len({x['pay'][:4] for x in a+b})!=1:
        raise ValueError('Single year required')
    return dict(matched=schedule(a)==schedule(b) and totals(a)==totals(b),
                full_match=not any(x['missed'] for x in a+b),
                clipped=sum(x['clipped'] for x in a+b),
                outside_used=[sum(x['reserve_used'] for x in rows) for rows in (a,b)])
