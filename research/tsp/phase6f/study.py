"""C06. Run with hash-locked physical C02 clip on stdin."""
import sys,json
from pathlib import Path
from datetime import date
import numpy as np
from scipy.special import logit
from evaluate import load,resample,holm,write,REPO
from model import logistic
from stats import curves
from scales import BASE,ADD,CAND,PAIRS,features,states,surrogate

ARMS=['B0',*ADD]


def label(rows,price):
    for i,q in enumerate(rows):
        q['end']=q['loss']=None
        if i+3<len(rows):
            z=rows[i+3]
            assert 12*(z['day'].year-q['day'].year)+z['day'].month-q['day'].month==3
            q['end']=z['day']
            q['loss']=int(price[z['ix']]<price[q['ix']])


def training(rows,yr):
    return [q for q in rows if q['end'] and q['end']<date(yr,1,1)]


def gate(y):
    return len(y)>=240 and min(sum(y),len(y)-sum(y))>=24


def walk(rows):
    ledger=[]
    for yr in range(1980,2011):
        train=training(rows,yr)
        test=[q for q in rows if q['day'].year==yr]
        if not test:continue
        y=np.array([r['loss'] for r in train],float)
        ok=bool(gate(y))
        ledger.append(dict(year=yr,n=len(y),positive=int(y.sum()),through=train[-1]['end'] if train else None,
                           ok=ok,issued=len(test) if ok else 0))
        if not ok:continue
        for r in test:r['pred']={'B0':y.mean()}
        for k,extra in ADD.items():
            def array(data):
                return np.array([[q[c] for c in BASE+extra] for q in data],float)
            p,_=logistic(array(train),y,array(test))
            if p is None or not np.isfinite(p).all():raise ArithmeticError(k)
            for r,v in zip(test,p):r['pred'][k]=float(v)
    return ledger


def units(y):
    intervals=[]
    for i in np.flatnonzero(y).tolist():
        if intervals and i-intervals[-1][1]<3:
            intervals[-1][1]=i
        else:intervals.append([i,i])
    sizes={a:b for a,b in intervals}
    g=[]
    i=0
    while i<len(y):
        j=sizes.get(i,i)
        g.append(list(range(i,j+1)))
        i=j+1
    return g,[ix for ix in g if y[ix[0]]]


def allowed(y):
    return len(units(y)[1])>=20 and len(y)-sum(y)>=24


def describe(y,p,ref):
    brier=np.mean((y-p)**2)
    v=p.clip(1e-6,1-1e-6)
    recall,fpr,pr=curves(y,p)
    _,coef=logistic(logit(v)[:,None],y,np.empty((0,1)),0.)
    return dict(n=len(y),observed=y.mean(),forecast=p.mean(),brier=brier,
        skill_B1=1-brier/np.mean((y-ref)**2),log_loss=-np.mean(y*np.log(v)+(1-y)*np.log1p(-v)),
        roc=np.trapezoid(recall,fpr),ap=np.diff(recall)@pr[1:],cal_intercept=coef[0],cal_slope=coef[1])


def assess(s,x,out):
    y=np.array([q['loss'] for q in s])
    idx=np.array([q['ix'] for q in s])
    p={k:np.array([r['pred'][k] for r in s]) for k in ARMS}
    err={k:(v-y)**2 for k,v in p.items()}
    scores=[dict(arm=k,**describe(y,v,p['B1'])) for k,v in p.items()]
    write(out/'results.csv',scores)
    cuts=[0,.05,.10,.20,.40,.60,.80,1]
    bins=[]
    for k,v in p.items():
        for l,h in zip(cuts,cuts[1:]):
            ix=(v>=l)&((v<h) if h<1 else (v<=1))
            bins.append(dict(arm=k,lower=l,n=int(ix.sum()),mean=v[ix].mean() if ix.any() else None,
                             frequency=y[ix].mean() if ix.any() else None))
    write(out/'calibration.csv',bins)
    panels=[]
    for key in ['high_p','alarm','weekly','month_up']:
        for flag in (0,1):
            ix=np.array([int(r[key]>=.5)==flag for r in s])
            if ix.any():
                panels.append(dict(feature=key,flag=flag,n=int(sum(ix)),loss_rate=y[ix].mean(),
                                   **{k:v[ix].mean() for k,v in err.items()}))
    write(out/'regimes.csv',panels)
    groups,pos=units(y)
    episodes=[]
    for j,g in enumerate(pos):
        for i in g:s[i]['episode']=j+1
        episodes.append(dict(id=j+1,first=s[g[0]]['day'],last_target=s[g[-1]]['end'],
                             months=len(g),positives=int(sum(y[g]))))
    write(out/'episodes.csv',episodes)
    raw=np.stack([err[b]-err[k] for k,b in PAIRS],axis=1)
    null=surrogate(x,idx)
    ok=bool(allowed(y))
    boot={}
    for length in (12,24):
        z=resample(raw,groups,length,out) if ok else dict(raw=[1.]*len(PAIRS),interval=[[None,None]]*len(PAIRS))
        z['holm']=holm(z['raw']+[null['raw']])
        boot[length]=z
    ledger=[]
    eras=np.array([(q['day'].year-1980)//5 for q in s])
    for j,(k,b) in enumerate(PAIRS):
        delta=raw[:,j]
        sums=np.array([sum(delta[g]) for g in pos])
        largest=max(abs(sums))/sum(abs(sums)) if sum(abs(sums)) else 1.
        leave=[float(np.delete(delta,g).mean()) for g in pos]
        periods=[float(delta[eras!=i].mean()) for i in sorted(set(eras))]
        passed=ok and min(leave+periods)>0 and largest<=.5 and delta.mean()>0
        result=dict(arm=k,ref=b,gain=delta.mean(),share=largest,omit_min=min(leave),
                    omit_max=max(leave),era_min=min(periods),era_max=max(periods))
        for length,z in boot.items():
            low,high=z['interval'][j]
            result.update({f'low{length}':low,f'high{length}':high,
                           f'p{length}':z['raw'][j] if ok else None,f'holm{length}':z['holm'][j] if ok else None})
            passed=passed and low>0 and z['holm'][j]<.05
        ledger.append(dict(**result,passed=bool(passed),episode_drops=leave,era_drops=periods))
    write(out/'contrasts.csv',[{k:v for k,v in r.items() if not k.endswith('_drops')} for r in ledger])
    null.update({f'holm{i}':v['holm'][-1] for i,v in boot.items()})
    controls=BASE+ADD['L1']+ADD['T1']+ADD['L3']+ADD['T3']
    cols=sum([ADD[k] for k in CAND],[])
    inventory={}
    for name in cols:
        v=np.array([q[name] for q in s])
        inventory[name]=dict(quartiles=np.percentile(v,[25,50,75]).tolist(),
            correlation={c:np.corrcoef(v,[q[c] for q in s])[0,1] for c in controls})
    return dict(n=len(y),positive=int(y.sum()),episodes=len(pos),groups=len(groups),
                support=ok,descriptor=null,scores=scores,trials=ledger,inventory=inventory,
                advanced=[k for k in CAND if all(r['passed'] for r in ledger if r['arm']==k and r['ref']!='C')])


def export(rows,out):
    events=[]
    for r in rows:
        if r['day'].year<1980:continue
        d=r['day']
        e=dict(observation=d,confirmed_ET=f'{d}T20:00',issued_ET=f'{d}T20:01' if 'pred' in r else None,
               end=r['end'],loss=r['loss'],episode=r.get('episode'),
               status='unsupported' if 'pred' not in r else 'censored' if not r['end'] else 'scored')
        e.update({k:r[k] for k in ('h4','h16','h64','slope','high_p','alarm','weekly','month_up')})
        e.update({'p_'+k:r.get('pred',{}).get(k) for k in ARMS})
        events.append(e)
    write(out/'events.csv',events)


def run(raw,out):
    if out.resolve().is_relative_to(REPO):raise ValueError('private output')
    days,prices=load(raw)
    price=np.array(prices,float)
    if not np.isfinite(price).all() or min(price)<=0 or days!=sorted(set(days)):
        raise ValueError('invalid')
    out.mkdir(exist_ok=False)
    me={i for i in range(len(days)-1) if days[i].month!=days[i+1].month}|{len(days)-1}
    x=np.log(price)
    high,fits=states(days,np.diff(x))
    write(out/'states.csv',fits)
    rows,alarms=features(days,price,high,me)
    label(rows,price)
    folds=walk(rows)
    write(out/'fits.csv',folds)
    s=[q for q in rows if 'pred' in q and q['end']]
    report=dict(sessions=len(days),eligible=len(rows),daily_alarms=int(alarms.sum()),
                scored=assess(s,x,out))
    export(rows,out)
    (out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':run(sys.stdin.buffer.read(),Path(sys.argv[1]))
