"""Strictly trailing market measurements and out-of-time state probabilities."""
import math
import numpy as np
from scipy.optimize import minimize

SCALES=(4,16,64)
BASE=['depth','momentum','vol21','monthly','weekly']
CAND=['H','V','M','C']
ADD={'B1':[],'L1':['ret21'],'T1':['vol63'],'L3':['ret4','ret16','ret64'],
     'T3':['vol4','vol16','vol64'],'H':['h4','h16','h64'],
     'V':['slope'],'M':['high_p'],'C':['alarm']}
PAIRS=[(k,b) for k in CAND for b in (['B1','L3','T3'] if k=='H' else ['B1','L1','T1'])]+[('M','C')]


def haar(x,s):
    if s not in SCALES or len(x)<s or not np.isfinite(x[-s:]).all():
        raise ValueError('incomplete scale')
    a=np.asarray(x[-s:])
    return float((a[s//2:]-a[:s//2]).sum()**2/s)


def slope(x):
    if x.shape[-1]!=252 or not np.isfinite(x).all():
        raise ValueError('variogram window')
    g=np.stack([np.mean((x[...,s:]-x[...,:-s])**2,axis=-1)/2 for s in SCALES],axis=-1)
    if (g<=0).any():
        raise ValueError('zero semivariance')
    # The log lags are equally spaced, so centered OLS assigns zero weight to 16.
    return (np.log(g[...,2])-np.log(g[...,0]))/math.log(16)


def change(r):
    """Index j of the output corresponds to price j (return j-1)."""
    a=np.zeros(len(r)+1,dtype=bool)
    z=0.
    for i in range(252,len(r)):
        ref=np.mean(r[i-252:i]**2)
        if ref<=0 or not np.isfinite(ref+r[i]):raise ValueError('invalid variance')
        z=max(0.,z+r[i]**2/(4*ref)-math.log(2)/2)
        if z>=5:
            a[i+1]=True
            z=0.
    return a


def forward(r,sd,prior=.5,keep=True):
    lo,hi=map(float,sd)
    if not 0<lo<hi or not 0<=prior<=1 or not np.isfinite(r).all():
        raise ValueError('invalid state')
    # Gaussian low/high likelihood ratio. High dominates extreme tails.
    ratios=hi/lo*np.exp(-.5*r*r*(lo**-2-hi**-2))
    loglike=-len(r)*math.log(hi*math.sqrt(2*math.pi))-.5*float(r@r)/(hi*hi)
    probs=[]
    for ratio in ratios.tolist():
        pred=.05+.9*prior
        norm=pred+(1-pred)*ratio
        loglike+=math.log(norm)
        prior=pred/norm
        if keep:probs.append(prior)
    return loglike,prior,np.asarray(probs)


def objective(a,u):
    """Negative mean forward log likelihood on RMS-scaled returns and its gradient."""
    lo,hi=a.tolist()
    v=u*u
    ratio=hi/lo*np.exp(-.5*v*(lo**-2-hi**-2))
    val=-len(u)*math.log(hi*math.sqrt(2*math.pi))-.5*v.sum()/hi**2
    p=.5
    dl=dh=gl=0.
    gh=float(v.sum()/hi**3-len(u)/hi)
    for z,l,h in zip(ratio.tolist(),(ratio*(v/lo**3-1/lo)).tolist(),
                     (ratio*(1/hi-v/hi**3)).tolist()):
        q=.05+.9*p
        w=q+(1-q)*z
        a1=(.9*dl*(1-z)+(1-q)*l)/w
        a2=(.9*dh*(1-z)+(1-q)*h)/w
        val+=math.log(w)
        gl+=a1
        gh+=a2
        p=q/w
        dl=.9*dl/w-p*a1
        dh=.9*dh/w-p*a2
    return -val/len(u),-np.array([gl,gh])/len(u)


def fit(train):
    rms=np.sqrt(np.mean(train**2))
    if len(train)<252 or not rms>0:raise ValueError('fit history')

    bounds=[(.1,1.),(1.0001,10.)]
    m=minimize(objective,[.7,1.7],jac=True,args=(train/rms,),method='L-BFGS-B',bounds=bounds,
               options=dict(ftol=1e-12,gtol=1e-8,maxiter=100))
    if not m.success:raise ArithmeticError(m.message)
    sd=m.x*rms
    edge=any(min(abs(v-l),abs(v-h))<1e-6 for v,(l,h) in zip(m.x,bounds))
    return sd,forward(train,sd,keep=False)[1],edge


def states(days,r):
    out=np.full(len(days),np.nan)
    folds=[]
    years=np.array([d.year for d in days])
    for year in range(1959,days[-1].year+1):
        j=np.flatnonzero(years==year)
        a,b=j[0],j[-1]
        # Return a-1 ends on first session in year, excluded from fit.
        sd,p,edge=fit(r[:a-1])
        out[j]=forward(r[a-1:b],sd,p)[2]
        folds.append(dict(year=year,through=days[a-1],n=int(a-1),low=sd[0],high=sd[1],
                          initial=p,edge=edge,occupancy=float(np.mean(out[j]>=.5))))
    return out,folds


def features(days,price,high,monthends):
    x=np.log(price)
    r=np.diff(x)
    peak=np.maximum.accumulate(price)
    alerts=change(r)
    result=[]
    w={}
    m=[]
    for i,d in enumerate(days):
        key=d.isocalendar()[:2]
        if i in monthends:
            m.append(i)
            if d.year>=1959:
                prev=[j for t,j in w.items() if t!=key][-39:]
                if len(prev)!=39 or len(m)<13 or i<273:raise ValueError('warmup')
                mo=price[m[-10:]]
                wk=price[prev]
                row=dict(day=d,ix=i,depth=price[i]/peak[i]-1,momentum=x[i]-x[m[-13]],
                         monthly=int(mo[-1]>mo.mean()),weekly=int(wk[-1]>wk.mean()),
                         month_up=int(price[i]>price[m[-2]]),slope=float(slope(x[i-251:i+1])),
                         high_p=high[i],alarm=int(alerts[i-20:i+1].any()))
                for s in SCALES:row['h'+str(s)]=haar(x[:i+1],s)
                for s in SCALES+(21,63):
                    row['vol'+str(s)]=float(r[i-s:i].std(ddof=1)*np.sqrt(252))
                    row['ret'+str(s)]=x[i]-x[i-s]
                if not np.isfinite(list(row.values())[1:]).all():raise ValueError('feature')
                result.append(row)
        w[key]=i
    return result,alerts


def signed(r,signs):
    return r*np.repeat(signs,4,axis=-1)[...,:len(r)]


def surrogate(x,idx):
    rng=np.random.Generator(np.random.PCG64(20261212))
    r=np.diff(x)
    ix=idx[:,None]+np.arange(-251,1)
    observed=float(slope(x[ix]).mean())
    draws=[]
    for start in range(0,999,25):
        signs=rng.choice([-1,1],size=(min(25,999-start),(len(r)+3)//4))
        paths=np.c_[np.zeros(len(signs)),np.cumsum(signed(r,signs),axis=1)]
        draws.extend(slope(paths[:,ix]).mean(1))
    v=np.array(draws)
    p=min(1.,2*(1+min(int(sum(v>=observed)),int(sum(v<=observed))))/1000)
    return dict(observed=observed,mean=v.mean(),null95=np.percentile(v,[2.5,97.5]).tolist(),raw=p)
