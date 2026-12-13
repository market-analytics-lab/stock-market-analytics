"""Annual landmark fits. Each forecast uses only origin state."""
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import date,timedelta
from itertools import product
import numpy as np
from scipy.special import expit
from scipy.optimize import minimize

DAY = timedelta(days=1)
ARMS = {'B1':list(range(7)), 'S':list(range(11)), 'D':list(range(9))+[11,12]}


def landmarks(days, prices, rows):
    p = np.asarray(prices,float)
    peaks = np.maximum.accumulate(p)
    logp = np.log(p)
    weeks, months = {}, {}
    for j,d in enumerate(days):
        weeks[d.isocalendar()[:2]] = j
        months[(d.year,d.month)] = j
    wk,mth = list(weeks),list(months)
    for i,r in enumerate(rows):
        if i<2:
            continue
        prev = rows[i-1]
        for age in range(0,r['wait'],7):
            t = r['confirmed'] + age*DAY
            if t+91*DAY>days[-1]:
                continue
            j = bisect_right(days,t)-1
            w = bisect_right(wk,t.isocalendar()[:2])-1
            m = bisect_right(mth,(t.year,t.month))-1
            if w<39 or m<13:
                continue
            weekly = p[[weeks[k] for k in wk[w-39:w]]]
            monthly = p[[months[k] for k in mth[m-13:m]]]
            x = [np.log1p(age/7),p[j]/peaks[j]-1,np.log(monthly[-1]/monthly[0]),
                 np.std(np.diff(logp[j-21:j+1]),ddof=1)*np.sqrt(252),
                 int(monthly[-1]>monthly[-10:].mean()),int(weekly[-1]>weekly.mean()),
                 int(r['direction']=='high'),abs(r['move']/prev['move']),
                 j-r['at'],r['at']-prev['at'],age,(r['confirmed']-prev['confirmed']).days]
            left = r['wait']-age
            y = (1 if r['next_size']=='S' else 2) if left<=91 else 0
            yield dict(t=t,id=i,x=x,y=y,stop=min(13,(left+6)//7))


def logistic(x,y,z):
    sd = x.std(0)
    mu = x.mean(0)
    sd[sd<1e-10] = 1
    train = (x-mu)/sd
    def obj(w):
        a = train@w[1:]+w[0]
        residual = expit(a)-y
        return (np.mean(np.logaddexp(0,a)-a*y)+.1*w[1:]@w[1:],
                np.r_[residual.mean(),train.T@residual/len(y)+.2*w[1:]])
    opt = minimize(obj,np.zeros(x.shape[1]+1),method='L-BFGS-B',jac=True,
                   options={'gtol':1e-9,'ftol':1e-12})
    if not opt.success:
        raise ArithmeticError(opt.message)
    return expit(((z-mu)/sd)@opt.x[1:]+opt.x[0])


def predict(train,test):
    x = np.array([r['x'] for r in train])
    y = np.array([r['y'] for r in train])
    n = np.array([r['stop'] for r in train])
    h = np.arange(1,14)
    ix,w = np.where(h<=n[:,None])
    a = np.c_[w+1,x[ix]]
    hit = (y[ix]>0)&(w+1==n[ix])
    b = np.c_[np.tile(h,len(test)),np.repeat([r['x'] for r in test],13,axis=0)]
    pred = {'B0':np.tile(np.bincount(y,minlength=3)/len(y),(len(test),1))}
    for arm,cols in ARMS.items():
        u,v = a[:,cols],b[:,cols]
        event = logistic(u,hit.astype(float),v).reshape(-1,13)
        big = logistic(u[hit],(y[ix[hit]]==2).astype(float),v).reshape(-1,13)
        survival = np.cumprod(1-event,axis=1)
        mass = np.c_[np.ones(len(test)),survival[:,:-1]]*event
        pred[arm] = np.c_[survival[:,-1],(mass*(1-big)).sum(1),(mass*big).sum(1)]
    return pred


def counts(rows):
    return {s:len({r['id'] for r in rows if r['y']==i}) for i,s in enumerate('SL',1)}


def markov(rows,cut):
    cells = Counter()
    for i in range(2,len(rows)-1):
        if rows[i+1]['confirmed']>=cut:
            break
        a,b,c = rows[i-1]['size'],rows[i]['size'],rows[i+1]['size']
        cells[b+c]+=1
        cells[a+b+c]+=1
    return {''.join(key):cells[''.join(key)] for n in (2,3) for key in product('SL',repeat=n)}


def smooth(cells,src):
    return (1+cells[src+'L'])/(2+cells[src+'L']+cells[src+'S'])


def uncertainty(diff):
    groups = defaultdict(list)
    for i,v in sorted(diff.items()):
        groups[i//2].append(v)
    n = len(groups)
    if n<20:
        return None
    a = np.array([sum(v) for v in groups.values()])
    b = np.array([len(v) for v in groups.values()])
    point = a.sum()/b.sum()
    starts = np.random.Generator(np.random.PCG64(20261212)).integers(n,size=(9999,(n+1)//2))
    ix = np.stack([starts,(starts+1)%n],axis=2).reshape(9999,-1)[:,:n]
    sample = a[ix].sum(1)/b[ix].sum(1)
    delete = (a.sum()-a)/(b.sum()-b)
    return dict(gain=point,ci=np.percentile(sample,[2.5,97.5]).tolist(),
                p=(1+int(np.sum(sample-point>=point)))/10000,
                delete_range=[delete.min(),delete.max()])


def holm(tests):
    mx = 0
    for i,k in enumerate(sorted(tests,key=lambda k:tests[k]['p'])):
        mx = max(mx,min(1,(len(tests)-i)*tests[k]['p']))
        tests[k]['adjusted'] = mx


def evaluate(days,prices,rows):
    data = list(landmarks(days,prices,rows))
    folds,held,mdiff = [],[],{}
    for year in range(1980,2011):
        cut = date(year,1,1)
        train = [r for r in data if r['t']+91*DAY<cut]
        test = [r for r in data if r['t'].year==year]
        cells = markov(rows,cut)
        support = counts(train)
        gate = min(support.values())>=20 and len({(r['t'].year,r['t'].month) for r in train})>=240
        folds.append(dict(year=year,train=support,test=len(test),eligible=gate,markov=cells))
        if min(cells.values())>=20:
            for i,r in enumerate(rows[2:-1],2):
                if r['confirmed'].year==year:
                    src = rows[i-1]['size']+r['size']
                    y = int(r['next_size']=='L')
                    mdiff[i]=(smooth(cells,src[-1])-y)**2-(smooth(cells,src)-y)**2
        if not gate or not test:
            continue
        pred = predict(train,test)
        for j,r in enumerate(test):
            held.append(dict(**r,**{k:v[j] for k,v in pred.items()}))
    ids = sorted({r['id'] for r in held})
    out = dict(folds=folds,origins=len(held),spells=len(ids),clusters=len({i//2 for i in ids}),
               destinations=dict(Counter(rows[i]['next_size'] or 'open' for i in ids)),
               within13=counts(held),markov_spells=len(mdiff),scores={},tests={})
    def eligible(ii):
        return all(sum(rows[i]['next_size']==s for i in ii)>=20 for s in 'SL')
    if held:
        y = np.eye(3)[[r['y'] for r in held]]
        indices = np.array([r['id'] for r in held])
        out['observed'] = y.mean(0).tolist()
        losses = {}
        for k in ['B0',*ARMS]:
            p = np.array([r[k] for r in held])
            err = ((y-p)**2).sum(1)
            losses[k] = {i:err[indices==i].mean() for i in ids}
            out['scores'][k]=dict(brier=np.mean(list(losses[k].values())),mean=p.mean(0).tolist())
    for k in ['S','D','M']:
        ii = mdiff if k=='M' else ids
        result = None
        if eligible(ii):
            delta = mdiff if k=='M' else {i:losses['B1'][i]-losses[k][i] for i in ids}
            result = uncertainty(delta)
        out['tests'][k]=result or dict(p=1,status='unavailable')
    holm(out['tests'])
    return out
