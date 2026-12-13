"""Paired verification on common monthly dates."""
import numpy as np
from scipy.special import logit
from model import groups,logistic


def ratio(a,b):
    return float(a/b) if b else None


def curves(y,p):
    ix=np.argsort(-p)
    take=np.r_[p[ix][1:]!=p[ix][:-1],True]
    tp=np.cumsum(y[ix])[take]
    n=np.arange(1,len(y)+1)[take]
    recall=np.r_[0,tp/y.sum()]
    fpr=np.r_[0,(n-tp)/(len(y)-y.sum())]
    precision=np.r_[1,tp/n]
    return recall,fpr,precision


def weights(y,block=12):
    g=groups(y)
    n=g[-1]+1
    rng=np.random.Generator(np.random.PCG64(20261212))
    starts=rng.integers(n,size=(9999,(n+block-1)//block))
    w=np.zeros((9999,n),dtype=np.int16)
    for j in range(block):
        cols=(starts[:,:(n+block-1-j)//block]+j)%n
        np.add.at(w,(np.arange(len(w))[:,None],cols),1)
    return w[:,g].astype(float)


def describe(y,p,b,w):
    bs=np.mean((p-y)**2)
    ref=np.mean((b-y)**2)
    r,f,q=curves(y,p)
    _,slope=logistic(logit(p)[:,None],y,np.empty((0,1)),0)
    pc=p.clip(1e-6,1-1e-6)
    bins=[]
    edges=[0,.05,.10,.20,.40,.60,.80,1.]
    for a,h in zip(edges,edges[1:]):
        mask=(p>=a)&((p<h) if h<1 else (p<=h))
        rec=dict(lower=a,n=int(mask.sum()))
        if mask.any():
            d=w@mask
            rates=(w@(mask*y))[d>0]/d[d>0]
            rec.update(mean=p[mask].mean(),positive=int(y[mask].sum()),frequency=y[mask].mean(),
                       band=np.percentile(rates,[2.5,97.5]).tolist(),resamples=len(rates))
        bins.append(rec)
    return dict(bs=bs,skill=1-bs/ref,loss=-np.mean(y*np.log(pc)+(1-y)*np.log1p(-pc)),
                roc=np.trapezoid(r,f),ap=np.diff(r)@q[1:],intercept_slope=slope,
                quantiles=np.percentile(p,[0,10,50,90,100]).tolist(),mean=p.mean(),bins=bins)


def panel(y,pred,idx):
    if not len(idx):
        return None
    t=y[idx]
    w=weights(t)
    return dict(start=int(idx[0]),end=int(idx[-1]),n=len(t),events=int(t.sum()),
                episodes=len(set(groups(t)[t==1])),rate=t.mean(),
                models={k:describe(t,p[idx],pred['B0'][idx],w) for k,p in pred.items()
                        if np.isfinite(p[idx]).all()})


def compare(y,pred,a,b):
    idx=np.flatnonzero(np.isfinite(pred[a])&np.isfinite(pred[b]))
    out=dict(comparator=a,candidate=b,n=len(idx),p=1.,status='unavailable')
    if not len(idx):
        return out
    t=y[idx]
    A=(t-pred[a][idx])**2
    B=(t-pred[b][idx])**2
    delta=A-B
    point=delta.mean()
    g=groups(t)
    pos=set(g[t==1])
    out.update(start=int(idx[0]),episodes=len(pos),events=int(t.sum()),bs=[A.mean(),B.mean()],gain=point)
    if len(pos)<20 or (1-t).sum()<24:
        return out
    drops=[delta[g!=j].mean() for j in sorted(pos)]
    out.update(status='tested',delete_range=[min(drops),max(drops)])
    for k in (12,24):
        w=weights(t,k)
        boot=w@delta/w.sum(1)
        out['ci'+str(k)]=np.percentile(boot,[2.5,97.5]).tolist()
        if k==12:
            out['p']=(1+int(np.sum(boot-point>=point)))/10000
    return out


def adjust(tests):
    mx=0
    for j,t in enumerate(sorted(tests,key=lambda t:t['p'])):
        mx=max(mx,min(1.,t['p']*(len(tests)-j)))
        t['holm']=mx
        t['advance']=bool(mx<.05 and min(t['ci12'][0],t['ci24'][0],t['delete_range'][0])>0)


def ranks(u,start):
    return {i:np.sort(u[start:i])[int(.9*(i-start))] for i in range(start+120,len(u))}


def calls(idx,y,u,thresholds,pivots):
    mask=np.array([u[i]>=thresholds[i] for i in idx])
    t=y[idx]
    c=idx[mask]
    hits=int(t[mask].sum())
    n=len(c)
    false=n-hits
    leads=[int(np.flatnonzero(pivots[i+1:i+4])[0])+1 for i in c if y[i]]
    clusters=c[np.r_[True,np.diff(c)>2]] if n else []
    ids=groups(y)
    targets=set(ids[idx[t==1]])
    caught={ids[i] for i in clusters if y[i]}
    return dict(n=len(idx),positive=int(t.sum()),episodes=len(targets),rate=t.mean(),
                calls=n,hits=hits,missed=int(t.sum())-hits,precision=ratio(hits,n),
                lift=ratio(hits,n*t.mean()),pod=ratio(hits,t.sum()),far=ratio(false,n),
                fpr=ratio(false,len(t)-t.sum()),per_year=n*12/len(t),false_year=false*12/len(t),
                median_lead=float(np.median(leads)) if leads else None,groups=len(clusters),
                group_hits=len(caught),missed_episodes=len(targets-caught),at80=int(sum(u[idx]>=.8)))
