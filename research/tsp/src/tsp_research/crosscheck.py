"""Independent development checks. Inputs are limited to the base replay."""
from datetime import date
from itertools import groupby
from bisect import bisect_right
from decimal import Decimal as D
from .evaluation import metrics, monthly, paired, cohorts


def oracle(prices,start):
    def endpoints(key):
        return [list(group)[-1] for _,group in groupby(prices,key)]
    weekly=endpoints(lambda s:date.fromisoformat(s).isocalendar()[:2])
    month=endpoints(lambda s:s[:7])
    peak=D(0)
    high={}
    for s,p in prices.items():
        peak=max(p,peak)
        if s>start:
            high[s]=peak
    checks={}
    for n,series in [(39,weekly),(10,month)]:
        for i,k in enumerate(series):
            if k<=start:
                continue
            avg=sum(prices[x] for x in series[i+1-n:i+1])/n
            checks[n,k]=(40 if prices[k]<avg else 100) if n==39 else int(prices[k]>avg)*100
    return high,checks


def validate(arm,r,signals,reference,days,nav,refs):
    high,checks=reference
    ends=[a for a,b in zip(days,days[1:]) if a[:7]!=b[:7]]+[days[-1]]
    if days[0] not in ends:
        raise ValueError('Opening')
    c,g=[monthly(refs[k],ends)[0] for k in ('B100','BG')]
    m=metrics(r,ends,nav,c,g)
    if arm in ("P3","C-flow"):
        lots=cohorts(r,nav)
        opening=r["daily"][-1]["shares"]["opening"]
        initial=sum(v*nav[days[-1]][k] for k,v in opening.items())
        if abs(initial+sum(x[3] for x in lots)-r["balance"])>D(".005"):
            raise ArithmeticError("Deposits")
    vector=paired(r,refs['B80-flow' if arm=='P3' else 'B80'],ends)
    if vector['matched']!=60 or abs(m['cost_overlay']-m['balance'])>.006:
        raise ArithmeticError('Measurement')
    if abs(m['turnover']-float(sum(x['turnover'] for x in r['trace'])))>1e-10:
        raise ArithmeticError('Turnover')
    for order in r['orders']:
        s=order.known[:10]
        if order.at!=days[bisect_right(days,s)]+'T10:00' or order.known[10:]!='T20:00':
            raise ArithmeticError('Order clock')
    if arm not in ('B10','P1','P2','P3'):
        return
    # Independent expectation using raw close groups, no state-machine calls.
    expected=[]
    regime=None
    first_jan=set()
    rung=0
    active=False
    for x in r['trace'][1:]:
        s=x['day']
        price=signals[s].close
        if high[s]!=signals[s].high:
            raise ArithmeticError('Running peak')
        p=None
        if arm=='P1' and (39,s) in checks:
            target=checks[39,s]
            if regime!=target or (s[5:7]=='01' and s[:4] not in first_jan):
                p=target
            if s[5:7]=='01':
                first_jan.add(s[:4])
            regime=target
        if arm in ('B10','P3') and (10,s) in checks:
            p=checks[10,s] if arm=='B10' else (100 if price<=high[s]*D('.9') else 80)
        if arm=='P2':
            if price<=high[s]*D('.9'):
                active=True
                target=100 if price<=high[s]*D('.8') else 90
                if target>rung:
                    p=rung=target
                    if x['weight']>=target:
                        p=None
            elif active and price==high[s]:
                active=False
                rung=0
                p=80
            elif not active and (10,s) in checks and s[5:7]=='12':
                p=80
        if p is not None and s<days[-1]:
            if arm!='P3' and abs(x['weight']-p)>D('1e-20'):
                expected.append((s,'allocate',p))
            if arm in ('P3','B10') and x['route']!=p:
                expected.append((s,'elect',p))
    observed=[(o.known[:10],o.kind,o.weights.get('C Fund',0)) for o in r['orders']]
    if expected!=observed:
        raise ArithmeticError('Base order divergence '+arm)
