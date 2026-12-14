"""C07 control panel receives the C05 close-only receipt, never historical candles."""
from datetime import date
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
from evaluate import load,write,holm,resample,REPO
from swings import detect
from model import logistic
from study import describe

BASE=['depth','mom','vol','monthly','weekly']
EXTRA={'B1':[],'P':['phase'],'L':['lag'],'D':['phase','lag'],'J':['phase','lag','pl'],
       'S':['shape'],'A':['phase','shape'],'I':['phase','shape','ps']}
TESTS=[s.split('/') for s in 'P/B1 L/B1 D/P J/D S/B1 S/L A/P A/S A/D I/A I/P I/J'.split()]

def inputs(phase,lag,shape=None):
    if phase not in (0,1) or lag not in (0,1) or shape not in (None,0,1):raise ValueError('binary')
    q=dict(phase=phase,lag=lag,pl=phase*lag)
    if shape is not None:q.update(shape=shape,ps=phase*shape)
    return q

def features(days,prices):
    events={e['at']:e for e in detect(days,prices)}
    anchor=next(i for i,d in enumerate(days) if d.year==1980)
    p=np.array(prices,float)
    x=np.log(p)
    peak=np.maximum.accumulate(p)
    m,w=[],[]
    e=None
    rows=[]
    for i,d in enumerate(days):
        if i and d.month!=days[i-1].month:m.append(i-1)
        if i and d.isocalendar()[:2]!=days[i-1].isocalendar()[:2]:w.append(i-1)
        e=events.get(i,e)
        if d.year<1959 or (i-anchor)%3 or not e or i<21 or len(m)<13 or len(w)<39:continue
        r=np.diff(x[i-21:i+1])
        flags=inputs(int(e['direction']=='low'),int(r[-3]>0 and r[-2]<0 and r[-1]>0))
        rows.append(dict(day=d,i=i,confirmed=e['confirmed'],cycle=e['id']//2,
            depth=p[i]/peak[i]-1,mom=x[m[-1]]-x[m[-13]],vol=r.std(ddof=1)*np.sqrt(252),
            monthly=int(p[m[-1]]>p[m[-10:]].mean()),weekly=int(p[w[-1]]>p[w[-39:]].mean()),**flags))
    return rows

def label(rows,days,p):
    for q in rows:
        i=q['i']
        q['end']=days[i+3] if i+3<len(days) else None
        q['y']=int(p[i+3]>p[i]) if q['end'] else None

def training(rows,year):
    return [q for q in rows if q['end'] and q['end']<date(year,1,1)]

def cells(rows,k):
    return [sum(q['phase']==i and q[k]==j for q in rows) for i in (0,1) for j in (0,1)]

def fit(train,test,arms):
    y=np.array([q['y'] for q in train],float)
    for q in test:q['B0']=float(y.mean())
    for arm in arms:
        def mat(rows):return np.array([[q[k] for k in BASE+EXTRA[arm]] for q in rows],float)
        pred,_=logistic(mat(train),y,mat(test))
        if pred is None or not np.isfinite(pred).all():raise ValueError(arm)
        for q,v in zip(test,pred):q[arm]=float(v)

def walk(rows):
    folds=[]
    for year in range(1980,2011):
        t=training(rows,year)
        m=len({q['day'].strftime('%Y-%m') for q in t})
        c=min(cells(t,'lag'))
        ok=m>=240 and min(Counter([q['y'] for q in t]).get(j,0) for j in (0,1))>=24 and c>=20
        z=[q for q in rows if q['day'].year==year]
        if ok:fit(t,z,['B1','P','L','D','J'])
        folds.append(dict(year=year,months=m,n=len(t),min_cell=c,issued=len(z) if ok else 0,
                          last_label=t[-1]['end'] if t else None))
    return folds

def counts(rows):
    def distinct(k,v):return len({q['cycle'] for q in rows if q[k]==v})
    return [distinct('y',j) for j in (0,1)]+[distinct('phase',j) for j in (0,1)]+[
        len({q['cycle'] for q in rows if q['phase']==i and q['lag']==j}) for i in (0,1) for j in (0,1)]

def calls(y,a):
    tp=int(sum(y*a));fp=int(sum(a))-tp
    def ratio(v,n):return float(v/n) if n else None
    return dict(calls=int(sum(a)),tp=tp,fp=fp,precision=ratio(tp,sum(a)),false_alarm=ratio(fp,sum(a)),
                detection=ratio(tp,sum(y)),fpr=ratio(fp,len(y)-sum(y)))

def analyze(s,out):
    y=np.array([q['y'] for q in s])
    ids=np.array([q['cycle'] for q in s])
    groups=[np.flatnonzero(ids==c) for c in np.unique(ids)]
    def col(k):return np.array([q[k] for q in s])
    scores=[];bins=[];loss={};alerts=[]
    for k in ['B0',*EXTRA]:
        if k not in s[0]:
            scores.append({**dict.fromkeys(scores[0]),'arm':k,'status':'no_validated_OHL'})
            continue
        v=col(k)
        loss[k]=(v-y)**2
        scores.append(dict(arm=k,status='close_only',**describe(y,v,col('B1'))))
        cut=[0,.05,.1,.2,.4,.6,.8,1.]
        for a,b in zip(cut,cut[1:]):
            ix=(v>=a)&((v<b)|(b==1))
            bins.append(dict(arm=k,lower=a,n=int(sum(ix)),forecast=v[ix].mean() if ix.any() else None,
                       observed=y[ix].mean() if ix.any() else None))
        a=np.zeros(len(s),int)
        for g in groups:
            hits=g[v[g]>=.8]
            if len(hits):a[hits[0]]=1
        alerts.append(dict(arm=k,raw=int(sum(v>=.8)),**calls(y,a)))
    alerts.append(dict(arm='lag_flag',raw=int(sum(col('lag'))),**calls(y,col('lag'))))
    write(out/'results.csv',scores);write(out/'bins.csv',bins);write(out/'calls.csv',alerts)
    ct=counts(s)
    delta=np.stack([loss[b]-loss[k] for k,b in TESTS[:4]],axis=1)
    ok=[min(ct[:4])>=20,min(ct[:2])>=20 and min(len(set(ids[col('lag')==j])) for j in (0,1))>=20]+[min(ct)>=20]*2+[False]*8
    trials=[]
    for j,(k,b) in enumerate(TESTS):
        avail=j<4
        omit=[float(np.delete(delta[:,j],g).mean()) for g in groups] if avail else []
        trials.append(dict(arm=k,ref=b,status='tested' if ok[j] else 'support' if avail else 'no_validated_OHL',
                    gain=float(delta[:,j].mean()) if avail else None,omit_min=min(omit,default=None),
                    omit_max=max(omit,default=None),passed=ok[j] and min(omit)>0))
    for n in (3,6):
        z=resample(delta,groups,n,out)
        adj=holm([z['raw'][j] if ok[j] else 1. for j in range(len(TESTS))])
        for j,t in enumerate(trials):
            l,h=z['interval'][j] if ok[j] else (None,None)
            t.update({f'lo{n}':l,f'hi{n}':h,f'p{n}':z['raw'][j] if ok[j] else None,f'holm{n}':adj[j] if ok[j] else None})
            t['passed']=t['passed'] and l>0 and adj[j]<.05
    write(out/'trials.csv',trials)
    return dict(n=len(s),up=int(y.sum()),cycles=len(groups),counts=ct,cell_sizes=cells(s,'lag'),
                lag_cycles=len(set(ids[col('lag')==1])),admitted_shapes=0)

def run(raw,out):
    if out.resolve().is_relative_to(REPO):raise ValueError('outside repo only')
    d,p=load(raw)
    rows=features(d,p)
    label(rows,d,p)
    write(out/'folds.csv',walk(rows))
    s=[q for q in rows if 'B0' in q]
    report=analyze([q for q in s if q['end']],out)
    report.update(issued=len(s),censored=sum(not q['end'] for q in s))
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    write(out/'events.csv',[dict(observed=q['day'],bar_ET=str(q['day'])+'T20:00',issued_ET=str(q['day'])+'T20:01',
            phase_confirmed=q['confirmed'],mature_ET=str(q['end'])+'T20:00' if q['end'] else None,
            **{k:q[k] for k in ['cycle','phase','lag','y','B0','B1','P','L','D','J']}) for q in s])

if __name__=='__main__':run(sys.stdin.buffer.read(),Path(sys.argv[1]))
