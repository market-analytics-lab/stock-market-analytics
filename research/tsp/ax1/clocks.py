"""AX1 two decision clocks. No discretionary orders."""
from bisect import bisect_right
from collections import Counter
from datetime import date
import numpy as np
from engine import depth
from evaluate import write,resample,holm
from model import logistic
from study import describe

BASE=['drawdown','momentum','volatility','above_month','above_week']

def forward(index,i):
    if i is None or i+63>=len(index):return {}
    z=index[i:i+64]/index[i]
    e,b=z[-1]-1
    worst=int(z[:,0].argmin())
    loss=1-z[worst,0]
    return dict(equity=e,bills=b,excess=e-b,loss=loss,deep=bool(loss>=.10-1e-14),
        max_dd=depth(z[:,0]).max(),underwater=int(sum(z[:,0]<1)),worst_lag=worst)

def review(weeks,i,restore):
    k=bisect_right(weeks,i)
    if k==len(weeks):return None,'tail'
    j=weeks[k]
    if restore is not None and restore<=j:return None,'restored'
    return j,'eligible'

def predictors(eq,months,weeks,s,j):
    m=[t for t in months if t<j][-13:]
    w=[t for t in weeks if t<=j][-39:]
    if j<21 or len(w)!=39 or len(m)!=13 or w[-1]!=j or s>j:
        raise ValueError('incomplete history')
    return dict(drawdown=eq[j]/max(eq[:j+1])-1,momentum=np.log(eq[m[-1]]/eq[m[0]]),
        volatility=np.std(np.diff(np.log(eq[j-21:j+1])),ddof=1)*np.sqrt(252),
        above_month=int(eq[m[-1]]>eq[m[-10:]].mean()),above_week=int(eq[j]>=eq[w].mean()),
        rebound=np.log(eq[j]/min(eq[s:j+1])))

def merge(rows):
    edge=-1
    k=0
    for q in rows:
        if q['i']>edge:k+=1
        edge=max(edge,max(q['i'],q.get('a') or 0)+63)
        q['group']=k
    return k

def detail(case,arm,d,index,start,months,weeks,spells,book,v,cost,lag):
    pos={day:t for t,day in enumerate(d)}
    turn={t:u for _,t,_,u in book}
    eq=index[:,0]
    rows=[]
    for num,h in enumerate(spells,1):
        s,i,z=[pos.get(h[key]) for key in ('signal','exit','restore')]
        assert i==s+1+lag and i>start
        q=dict(case=case,arm=arm,id=num,xgroup=h['cluster'],signal=d[s],exit=d[i],restore=h['restore'],
               i=i,days=h['sessions'],whipsaw=h['whipsaw'],premature=h['premature'])
        high=eq[start:i+1].max()
        rec=np.flatnonzero(eq[i:]>=high)
        q['regain']=d[i+rec[0]] if len(rec) else None
        f=forward(index,i)
        if f:
            q.update({'exit_'+k:v1 for k,v1 in f.items()})
            q.update(exit_end=d[i+63],false_exit=bool(f['excess']>=0),x01_false=not f['deep'],
                     bill_edge=-f['excess'],worst_date=d[i+f['worst_lag']])
        if z is not None:
            # Start before the cost of selling. End after restoration.
            opening=v[i-start]/(1-turn[i]*cost/10000)
            fixed=v[z-start]/opening
            risk=eq[z]/eq[i]
            t=pos[h['low']]
            rebound=h['recovery_to_fill']
            q.update(fixed_return=fixed-1,spell_equity=risk-1,advantage=fixed-risk,
                active_log=np.log(fixed/risk),avoided_log=h['avoided_log'],missed_log=h['missed_log'],
                flat_log=h['flat_log'],rebound_to_restore=rebound,
                participation=(v[z-start]/v[t-start]-1)/rebound if rebound>0 else None)
        if arm=='X-F39':
            j,status=review(weeks,i,z)
            q['review_status']=status
            if j is not None:
                q.update(review=d[j],**predictors(eq,months,weeks,s,j))
                a=j+1+lag
                if a<len(d):
                    q.update(a=a,review_fill=d[a],immediate=bool(z is not None and z<=a))
                    g=forward(index,a)
                    if g:
                        q.update({'review_'+k:v1 for k,v1 in g.items()})
                        end=max(a,min(z or a+63,a+63))
                        q.update(review_end=d[a+63],beat=int(g['excess']>0),
                          breach=bool(eq[j+1:a+64].min()<eq[s:j+1].min()),
                          residual_days=end-a,residual_excess=eq[end]/eq[a]-index[end,1]/index[a,1],
                          shortfall=eq[end]/eq[a]-v[end-start]/v[a-start])
        rows.append(q)
    merge(rows)
    return rows

def training(rows,year):
    return [q for q in rows if q.get('review_end') and q['review_end']<date(year,1,1)]

def supported(n0,n1):return min(n0,n1)>=20

def fit(rows):
    folds=[]
    for year in range(1967,2011):
        train=training(rows,year)
        test=[q for q in rows if 'review' in q and q['review'].year==year]
        y=np.array([q['beat'] for q in train],float)
        n=int(y.sum())
        ok=supported(len(y)-n,n)
        folds.append(dict(year=year,negative=len(y)-n,positive=n,eligible=len(test),
                          supported=ok,issued=len(test) if ok else 0))
        if not test or not ok:continue
        for q in test:q['B0']=y.mean()
        for name,cols in [('B1',BASE),('AX1',BASE+['rebound'])]:
            def matrix(frame):return np.array([[q[k] for k in cols] for q in frame])
            p,_=logistic(matrix(train),y,matrix(test))
            if p is None or not np.isfinite(p).all():raise ArithmeticError(name)
            for q,x in zip(test,p):q[name]=float(x)
    return folds

def estimate(rows,out):
    s=[q for q in rows if 'AX1' in q and 'beat' in q]
    keys=sorted(set(q['group'] for q in s))
    g=[[i for i,q in enumerate(s) if q['group']==k] for k in keys]
    c=[len(set(q['group'] for q in s if q['beat']==k)) for k in (0,1)]
    report=dict(trial='AX1 vs B1',scored=len(s),clusters=len(g),class_clusters=c,
                inference='unavailable',passed=False)
    if not s:return report
    y=np.array([q['beat'] for q in s])
    pred={k:np.array([q[k] for q in s]) for k in ['B0','B1','AX1']}
    report['scores']={}
    for k,v in pred.items():
        r=dict(mean=v.mean(),brier=np.mean((v-y)**2))
        if min(c)>0 and v.std()>1e-10:r.update(describe(y,v,pred['B1']))
        edges=[0,.05,.10,.20,.40,.60,.80,1.00000001]
        r['bins']=[]
        for a,b in zip(edges,edges[1:]):
            t=(v>=a)&(v<b)
            r['bins'].append([a,int(sum(t)),v[t].mean() if t.any() else None,y[t].mean() if t.any() else None])
        report['scores'][k]=r
    delta=(pred['B1']-y)**2-(pred['AX1']-y)**2
    report['gain']=delta.mean()
    if not supported(*c):return report
    totals=np.array([abs(delta[h].sum()) for h in g])
    share=totals.max()/totals.sum() if totals.sum() else 1.
    low=min(np.delete(delta,h).mean() for h in g)
    report.update(inference='computed',concentration=share,omit_min=low,passed=bool(low>0 and share<=.5))
    for n in [3,6]:
        b=resample(delta[:,None],g,n,out)
        report[str(n)]=b
        report['passed']=report['passed'] and b['holm'][0]<.05 and b['interval'][0][0]>0
    return report
