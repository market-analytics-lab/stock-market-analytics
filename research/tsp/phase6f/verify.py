"""Independent readback of C06 outputs. No model selection or new trials."""
import csv,sys,json,math,hashlib
from pathlib import Path
import numpy as np
from scipy.special import expit

def check(data,out):
    assert hashlib.sha256(data).hexdigest()=='3f878bd68182ca733fca6594a427c38cfa6ff2ab7b056b5ac7ef4cdb2ee93f64'
    def read(key):
        with (out/(key+'.csv')).open() as f:return list(csv.DictReader(f))
    d,p=zip(*csv.reader(data.decode().splitlines()))
    x=np.log(np.array(p,float))
    r=np.diff(x)
    months={q[:7]:i for i,q in enumerate(d)}
    ends=list(months.values())
    m=ends.index(months['1980-01'])
    rows=read('events')
    assert len(rows)==len(ends)-m==372
    filt={}
    for z in read('states'):
        a,b=float(z['low']),float(z['high'])
        i=int(z['n'])
        assert 0<a<b and d[i]==z['through'] and d[i+1][:4]==z['year']
        h=.5
        for j,v in enumerate(r,1):
            if d[j][:4]>z['year']:break
            u=.95*h+.05*(1-h)
            odds=math.log(u/(1-u))+math.log(a/b)+.5*((v/a)**2-(v/b)**2)
            h=expit(odds)
            if j==i:assert abs(h-float(z['initial']))<1e-10
            if j>i:filt[j]=h
    alarms=set()
    accum=0
    for j in range(253,len(x)):
        v=r[j-253:j-1]
        ref=(v@v)/252
        accum=max(0,accum+.25*r[j-1]**2/ref-.5*math.log(2))
        if accum>=5:
            alarms.add(j)
            accum=0
    for t,q in enumerate(rows,m):
        i=ends[t]
        assert d[i]==q['observation'] and q['issued_ET']==d[i]+'T20:01'
        assert abs(filt[i]-float(q['high_p']))<1e-10
        assert int(q['alarm'])==bool(alarms.intersection(range(i-20,i+1)))
        gamma=[]
        v=x[i-251:i+1]
        for k in (4,16,64):
            weights=np.repeat([-1.,1.],k//2)/math.sqrt(k)
            assert abs((v[-k:]@weights)**2-float(q[f'h{k}']))<1e-11
            gamma.append(np.var(v[k:]-v[:-k])+np.mean(v[k:]-v[:-k])**2)
        assert abs(np.polyfit(np.log([4,16,64]),np.log(gamma),1)[0]-float(q['slope']))<1e-10
        if t+3<len(ends):
            j=ends[t+3]
            assert q['end']==d[j] and int(q['loss'])==int(x[j]<x[i])
        else:assert q['status']=='censored' and not q['loss']
    # Rebuild 1980 baseline from raw weekly and monthly closes, solve by Newton.
    from datetime import date
    weeks={}
    f=[]
    y=[]
    for t,i in enumerate(ends[:m+12]):
        if d[i]<'1959':continue
        key=date.fromisoformat(d[i]).isocalendar()[:2]
        for j in range(i):
            wk=date.fromisoformat(d[j]).isocalendar()[:2]
            if wk!=key:weeks[wk]=float(p[j])
        w=list(weeks.values())[-39:]
        f.append([math.exp(x[i]-max(x[:i+1]))-1,x[i]-x[ends[t-12]],np.std(r[i-21:i],ddof=1)*math.sqrt(252),
                  float(p[i])>sum(float(p[j]) for j in ends[t-9:t+1])/10,w[-1]>sum(w)/39])
        if t+3<m:y.append(int(x[ends[t+3]]<x[i]))
    f=np.array(f)
    n=len(y)
    assert n==249
    a=np.column_stack([np.ones(len(f)),(f-f[:n].mean(0))/f[:n].std(0)])
    t=a[:n]
    beta=np.zeros(6)
    reg=np.diag([0]+[.2]*5)
    for _ in range(12):
        prob=expit(t@beta)
        h=(t.T*(prob*(1-prob)))@t/n+reg
        beta-=np.linalg.solve(h,t.T@(prob-y)/n+reg@beta)
    np.testing.assert_allclose(expit(a[-12:]@beta),[float(q['p_B1']) for q in rows[:12]],atol=1e-6)
    scores={}
    for arm in read('results'):
        key=arm['arm']
        s=math.fsum((float(q['p_'+key])-int(q['loss']))**2 for q in rows[:-3])/369
        assert abs(s-float(arm['brier']))<1e-12
        scores[key]=s
    pairs=read('contrasts')
    for q in pairs:assert abs(scores[q['ref']]-scores[q['arm']]-float(q['gain']))<1e-12
    desc=json.loads((out/'report.json').read_text())['scored']['descriptor']
    for b in ['12','24']:
        order=sorted([(float(q['p'+b]),float(q['holm'+b])) for q in pairs]+[(desc['raw'],desc['holm'+b])])
        bound=0
        for j,(raw,adj) in enumerate(order):
            bound=min(1,max(bound,(14-j)*raw))
            assert abs(bound-adj)<1e-12
    print('Verified 372 features, 369 outcomes, 12 Newton forecasts, 10 scores, 13 gains, two Holm families.')

if __name__=='__main__':check(sys.stdin.buffer.read(),Path(sys.argv[1]))
