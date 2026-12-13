"""C05. Inputs to geometry end at the confirmation close."""
from datetime import date, timedelta
import numpy as np
from swings import detect
from score import logistic

H = timedelta(days=91)
PATHS = ('E','D','Ea','Da')
ARMS = ('B0','B1','L1','L2','S') + PATHS
PAIRS = [(a,b) for a in ('S',)+PATHS for b in ('B1','L2' if a=='S' else 'L1')]
PAIRS += [('D','E'),('Da','Ea'),('E','Ea'),('D','Da')]


def prefix(logs):
    if len(logs)!=63 or not np.isfinite(logs).all():
        raise ValueError('missing prefix')
    centered=logs-np.mean(logs)
    if np.ptp(logs)==0:
        return None
    return centered/np.std(logs),centered


def distance(x,y,warp):
    if len(x)!=len(y) or not np.isfinite([x,y]).all() or not len(x):
        raise ValueError('alignment')
    if not warp:
        return float(np.linalg.norm(np.subtract(x,y)))
    n=len(x)
    prev=[float('inf')]*(n+1)
    prev[0]=0.
    for i in range(1,n+1):
        row=[float('inf')]*(n+1)
        for j in range(max(1,i-5),min(n,i+5)+1):
            row[j]=(x[i-1]-y[j-1])**2+min(prev[j-1],prev[j],row[j-1])
        prev=row
    return float(prev[n]**.5)


def ratios(t0,t1,a0,a1):
    if not t0 or not a0:
        return None
    return [t1/t0,a1/a0]


def features(days,prices,events):
    logs=np.log(np.array(prices,float))
    p=np.array(prices,float)
    peaks=np.maximum.accumulate(p)
    weeks,months={},{}
    out=[]
    ix={e['at']:e for e in events}
    for j,d in enumerate(days):
        if j in ix:
            e=ix[j]
            i=e['id']
            row=dict(id=i,cycle=i//2,side=e['direction'],extreme=e['extreme'],
                     t=d,end=d+H,lag=e['lag'],at=j)
            out.append(row)
            if i<2 or j<63 or len(weeks)<39 or len(months)<13:
                row['skip']='warmup'
            else:
                prev=events[i-1]
                a,b,c=logs[[events[i-2]['ix'],prev['ix'],e['ix']]]
                r=ratios(prev['duration'],e['duration'],abs(b-a),abs(c-b))
                paths=prefix(logs[j-62:j+1])
                if r is None or paths is None:
                    row['skip']='zero denominator' if r is None else 'flat'
                else:
                    w=p[list(weeks.values())[-39:]]
                    m=p[list(months.values())[-13:]]
                    base=[p[j]/peaks[j]-1,np.log(m[-1]/m[0]),
                          np.diff(logs[j-21:j+1]).std(ddof=1)*np.sqrt(252),
                          int(m[-1]>m[-10:].mean()),int(w[-1]>w.mean())]
                    row.update(paths=paths,start=days[j-62],base=base,S=r,
                               lags=[logs[j]-logs[j-k] for k in (21,63)])
        # Do not expose incomplete weekly or monthly observations.
        if j+1<len(days) and days[j+1].isocalendar()[:2]!=d.isocalendar()[:2]:
            weeks[d.isocalendar()[:2]]=j
        if j+1<len(days) and days[j+1].month!=d.month:
            months[(d.year,d.month)]=j
    return out


def label(r,events,cut):
    if r['end']>cut:
        return None
    i=r['id']+1
    return int(i<len(events) and events[i]['confirmed']<=r['end'])


def eligible(q,s):
    return ('paths' in s and s['cycle']!=q['cycle'] and s['end']<q['start'])


def pick(ranked):
    keep=[]
    for dist,s in sorted(ranked,key=lambda pair:(pair[0],pair[1]['t'])):
        if all(s['cycle']!=a['cycle'] and abs(s['t']-a['t'])>=H
               and abs(s['at']-a['at'])>=63 for _,a in keep):
            keep.append((dist,s))
            if len(keep)==5:
                break
    return keep


def matches(q,history):
    pool=[s for s in history if eligible(q,s)]
    result={}
    for name in PATHS:
        k=int(name.endswith('a'))
        x=q['paths'][k]
        result[name]=pick([(distance(x,s['paths'][k],name.startswith('D')),s)
                           for s in pool])
    return result


def attach(rows,events,cut):
    for i,q in enumerate(rows):
        if 'paths' not in q:
            continue
        found=matches(q,rows[:i])
        if min(map(len,found.values()))<5:
            q['skip']='neighbors'
            continue
        q['neighbors']={k:[(s['id'],d,label(s,events,q['start'])) for d,s in group]
                        for k,group in found.items()}
        q['votes']={k:sum(y for _,_,y in v)/5 for k,v in q['neighbors'].items()}
    for q in rows:
        q['y']=label(q,events,cut)
        if q['y'] is None:
            q['skip']='censored'


def cols(q,k):
    extra=(q['lags'][:int(k[-1])] if k.startswith('L') else q['S'] if k=='S'
           else [q['votes'][k]] if k in PATHS else [])
    return q['base']+extra


def train_at(rows,cut):
    return [r for r in rows if r['end']<cut and not r.get('skip') and r['y'] is not None]


def walk(rows):
    folds=[]
    for y in range(1980,2011):
        train=train_at(rows,date(y,1,1))
        test=[r for r in rows if r['t'].year==y and not r.get('skip')]
        labels=np.array([r['y'] for r in train],float)
        pos=int(labels.sum())
        ok=min(pos,len(train)-pos)>=20
        folds.append(dict(year=y,yes=pos,no=len(train)-pos,origins=len(test),support=ok))
        if not test or not ok:
            continue
        for k in ARMS:
            if k=='B0':
                prob=np.full(len(test),labels.mean())
            else:
                def matrix(data):
                    return np.array([cols(r,k) for r in data],float)
                prob=logistic(matrix(train),labels,matrix(test))
            for r,v in zip(test,prob):
                r.setdefault('pred',{})[k]=float(v)
    return folds


def clusters(rows):
    groups=[]
    for i,q in enumerate(rows):
        if i==0 or (rows[i-1]['cycle']!=q['cycle'] and rows[i-1]['end']<=q['t']):
            groups.append([])
        groups[-1].append(i)
    return groups
