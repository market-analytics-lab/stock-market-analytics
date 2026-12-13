"""Independent completed-month translation and conventional controls."""
from datetime import date
import csv
import numpy as np
from scipy.special import expit,logit
from scipy.optimize import minimize

START=12*(1930-1871)
NATIVE=12*(1990-1871)
MODERN=12*(1980-1871)


def read(path):
    with open(path) as f:
        rows=list(csv.reader(f))
    dates=[date.fromisoformat(x) for x,_ in rows]
    p=np.array([float(x) for _,x in rows])
    if not dates or not np.isfinite(p).all() or min(p)<=0:
        raise ValueError('bad prices')
    return dates,p


def completed(d,p,last):
    keep=[i for i,t in enumerate(d) if t<=last]
    if len(keep)!=len(set(d[i] for i in keep)) or len(d)!=len(p):
        raise ValueError('duplicate or alignment')
    if any(d[i]!=date(1871+j//12,j%12+1,1) for j,i in enumerate(keep)):
        raise ValueError('monthly gap')
    if not keep or d[keep[-1]]!=last or last>date(2010,12,1):
        raise ValueError('boundary')
    return [d[i] for i in keep],p[keep]


def feature(p,i):
    if i<26:
        raise ValueError('warm up')
    v=p[i-14:i+1]
    r=np.log(v[1:]/v[:-1])
    u=np.diff(v)
    ratio=u.sum()/abs(u).sum() if np.any(u) else 0.
    m=2*np.pi*(i%12)/12
    a=2*np.pi*i/48
    return [*[np.log(p[i]/p[i-k]) for k in (1,3,6,12)],
            np.log(p[i]/p[i-3])-np.log(p[i-3]/p[i-6]),
            p[i]/v[-12:].mean()-1,p[i]/max(v[-12:])-1,p[i]/min(v[-12:])-1,
            r[-6:].std()*np.sqrt(12),r[-13:].std()*np.sqrt(12),ratio,
            np.sin(m),np.cos(m),np.sin(a),np.cos(a),np.sin(a/2)]


def pivot(p,i):
    if i<26 or i+12>=len(p):
        return None
    high=p[i]/min(p[i-6:i])-1
    low=max(p[i-6:i])/p[i]-1
    def both(k,n,incoming,out):
        region=p[i-k:i+k+1]
        f=p[i+1:i+n+1]
        return (p[i]==max(region) and high>=incoming and min(f)/p[i]-1<=-out,
                p[i]==min(region) and low>=incoming and max(f)/p[i]-1>=out)
    h,l=both(2,6,.025,.06)
    H,L=both(5,12,.05,.16)
    return [h and not H,l and not L,H,L]


def prepare(p):
    x=np.full((len(p),16),np.nan)
    labels=np.zeros((len(p),4),bool)
    y=np.full((len(p),4),np.nan)
    for i in range(26,len(p)):
        x[i]=feature(p,i)
        if i+12<len(p):
            labels[i]=pivot(p,i)
    for i in range(len(p)-15):
        y[i]=labels[i+1:i+4].any(0)
    return x,labels,y


def original(x,y,z):
    if len(x)<240 or not np.isfinite(y).all():
        raise ValueError('training')
    mu=x.mean(0)
    sd=x.std(0).clip(1e-7)
    a=((x-mu)/sd).clip(-5,5)
    b=((z-mu)/sd).clip(-5,5)
    base=y.mean(0).clip(.0001,.9999)
    bias=logit(base)
    w=np.zeros((16,y.shape[1]))
    for step in range(260):
        err=expit((a@w+bias).clip(-25,25))-y
        rate=.24/(1+step/150)
        bias-=rate*err.mean(0)
        w-=rate*(a.T@err/len(a)+.08*w)
    return expit((b@w+bias).clip(-25,25)),base


def forecast(x,y,strict):
    n=len(x)-15
    probs=np.full((n,4),np.nan)
    bases=probs.copy()
    for i in range(START,n,60):
        train=slice(27,i-14-int(strict))
        z=slice(i,min(n,i+60))
        probs[z],bases[z]=original(x[train],y[train],x[z])
    return probs,bases


def logistic(x,y,z,penalty=.1):
    mu=x.mean(0)
    sd=x.std(0)
    valid=sd>1e-12
    if not valid.any() or not 0<y.mean()<1:
        return None,None
    sd[~valid]=1
    a=(x-mu)/sd
    def obj(w):
        v=a@w[1:]+w[0]
        e=expit(v)-y
        return (np.mean(np.logaddexp(0,v)-v*y)+penalty*w[1:]@w[1:],
                np.r_[e.mean(),a.T@e/len(e)+2*penalty*w[1:]])
    opt=minimize(obj,np.zeros(x.shape[1]+1),method='L-BFGS-B',jac=True,
                 options={'gtol':1e-10,'ftol':1e-13})
    if not opt.success:
        raise ArithmeticError(opt.message)
    slopes=opt.x[1:]/sd
    bias=opt.x[0]-mu@slopes
    return expit(z@slopes+bias),np.r_[bias,slopes].tolist()


def conventional(months,days,p):
    from tsp_research.development import sessions
    if (days[0]!=date(1957,3,4) or days[-1]!=date(2010,12,31) or
        any(not 0<(b-a).days<=7 for a,b in zip(days,days[1:])) or
        [str(d) for d in days if d.year>=2004]!=list(sessions())):
        raise ValueError('calendar')
    me,we={},{}
    for i,d in enumerate(days):
        me[d.replace(day=1)]=i
        we[d.isocalendar()[:2]]=i
    out=np.full((len(months),5),np.nan)
    weeks=list(we)
    dailymax=np.maximum.accumulate(p)
    for i,t in enumerate(months):
        if i<12 or months[i-12] not in me:
            continue
        j=me[t]
        w=weeks.index(days[j].isocalendar()[:2])
        wc=p[[we[k] for k in weeks[w-39:w]]]
        out[i]=[p[j]/dailymax[j]-1,np.log(p[j]/p[me[months[i-12]]]),
                np.diff(np.log(p[j-21:j+1])).std(ddof=1)*np.sqrt(252),
                p[j]>p[[me[k] for k in months[i-9:i+1]]].mean(),wc[-1]>wc.mean()]
    return out


def groups(y):
    # One cluster per positive run. All negative months are singleton units.
    return np.cumsum(np.r_[True,~((y[1:]==1)&(y[:-1]==1))])-1


def support(y,cal=False):
    return (len(y)>=240 and min(y.sum(),len(y)-y.sum())>=24 and
            (not cal or len(set(groups(y)[y==1]))>=20))


def comparisons(p,y,u,daily):
    n=len(u)
    pred={k:np.full(n,np.nan) for k in ['B0','M','K','MU','D','B1']}
    pred['U']=u
    depth=p[:n]/np.maximum.accumulate(p[:n])-1
    x=np.c_[depth,logit(u)]
    folds=[]
    for i in range(START,n):
        pred['B0'][i]=y[27:i-15].mean()
    for i in range(START,n,60):
        stop=i-15
        z=slice(i,min(n,i+60))
        early=np.arange(27,stop)
        prior=np.arange(START,stop)
        observed=y[prior]
        meta=dict(year=1871+i//12,last=stop-1,oof=len(prior),positives=int(observed.sum()),
                  episodes=len(set(groups(observed)[observed==1])) if len(prior) else 0,
                  K=None,daily=0)
        if support(y[early]):
            pred['M'][z],_=logistic(x[early,:1],y[early],x[z,:1])
        if support(observed,True):
            for k,features in [('K',x[:,1:]),('MU',x),('pairedM',x[:,:1])]:
                if k not in pred:
                    pred[k]=np.full(n,np.nan)
                pred[k][z],meta[k]=logistic(features[prior],observed,features[z])
        if i>=MODERN:
            eligible=early[np.isfinite(daily[early]).all(1)]
            meta['daily']=len(eligible)
            if support(y[eligible]):
                for k,j in [('D',1),('B1',5)]:
                    pred[k][z],_=logistic(daily[eligible,:j],y[eligible],daily[z,:j])
        folds.append(meta)
    pred.setdefault('pairedM',np.full(n,np.nan))
    return pred,folds
