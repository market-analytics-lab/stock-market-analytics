"""C02 event clock and unconditional descriptive risk sets."""
from datetime import date
from decimal import Decimal as D
from collections import Counter
import numpy as np


def detect(days, prices):
    if len(days) != len(prices) or not days:
        raise ValueError('alignment')
    events = []
    hi = lo = 0
    seek = None
    for i,p in enumerate(prices):
        if not p.is_finite() or p <= 0 or (i and not 0 < (days[i]-days[i-1]).days <= 7):
            raise ValueError('bad tape')
        if p > prices[hi]:
            hi = i
        if p < prices[lo]:
            lo = i
        if seek != 'low' and p*100 <= prices[hi]*92:
            kind, j, seek = 'high', hi, 'low'
        elif seek != 'high' and p*100 >= prices[lo]*108:
            kind, j, seek = 'low', lo, 'high'
        else:
            continue
        event = dict(id=len(events), direction=kind, extreme=days[j], confirmed=days[i],
                     ix=j, at=i, lag=(days[i]-days[j]).days, lag_sessions=i-j,
                     move=None, size=None, duration=None, sessions=None)
        if events:
            k = events[-1]['ix']
            move = prices[j]/prices[k]-1
            event.update(move=float(move), size='L' if abs(move)>=D('.16') else 'S',
                         duration=(days[j]-days[k]).days,sessions=j-k)
        events.append(event)
        hi = lo = i
    return events


def spells(events, end):
    for i,e in enumerate(events):
        nxt = events[i+1] if i+1<len(events) else None
        stop = nxt['confirmed'] if nxt else end
        yield dict(**e, cycle=i//2, wait=(stop-e['confirmed']).days,
                   next_size=nxt['size'] if nxt else None,
                   wait_sessions=nxt['at']-e['at'] if nxt else None)


def life(rows):
    s, a, b = 1., 0., 0.
    for k in range(1,1+max((r['wait']+6)//7 for r in rows)):
        risk = [r for r in rows if r['wait']>7*(k-1) and
                (r['next_size'] or r['wait']>=7*k)]
        if not risk:
            break
        c = Counter(r['next_size'] for r in risk if r['wait']<=7*k)
        n = len(risk)
        a += s*c['S']/n
        b += s*c['L']/n
        s *= 1-(c['S']+c['L'])/n
        yield dict(week=k,risk=n,small=c['S'],large=c['L'],hazard=(c['S']+c['L'])/n,
                   survival=s,inc_S=a,inc_L=b)


def summary(rows):
    def q(v):
        return np.percentile(v,[25,50,75]).round(3).tolist() if v else None
    groups = {'all':rows}
    for side in ['high','low']:
        g = [r for r in rows if r['direction']==side and r['size']]
        groups[side] = g
        for size in 'SL':
            groups[side+size] = [r for r in g if r['size']==size]
        for short in [True,False]:
            groups[side+('Short' if short else 'Long')] = [
                r for r in g if (r['duration']<=91)==short]
    out = {}
    for key,g in groups.items():
        m = [r for r in g if r['next_size']]
        legs = [r for r in g if r['size']]
        out[key] = dict(n=len(g),censored=len(g)-len(m),
                        next_S=sum(r['next_size']=='S' for r in m),
                        next_L=sum(r['next_size']=='L' for r in m),
                        wait=q([r['wait'] for r in m]),wait_sessions=q([r['wait_sessions'] for r in m]),
                        lag=q([r['lag'] for r in g]),move_pct=q([r['move']*100 for r in legs]),
                        duration=q([r['duration'] for r in legs]),sessions=q([r['sessions'] for r in legs]))
    return out
