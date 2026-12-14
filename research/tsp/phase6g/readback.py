"""Independent audit on original close-only receipt and derived outputs."""
from pathlib import Path
import csv,sys,math
import numpy as np
from scipy.special import expit
from evaluate import load

def check(raw,folder):
    d,p=load(raw)
    prices=np.array(p,float)
    def read(name):
        with (folder/(name+'.csv')).open() as f:return list(csv.DictReader(f))
    e=read('events')
    ix={str(day):j for j,day in enumerate(d)}
    base=ix['1980-01-02']
    assert len(e)==len(range(base,len(d),3))
    # Recompute the alternating confirmation clock with integer cents.
    cents=[int(v*100) for v in p]
    high=low=cents[0]
    state=None
    confirmations={}
    for i,v in enumerate(cents):
        low=min(low,v);high=max(high,v)
        if state!=0 and v*100<=high*92:state=0
        elif state!=1 and v*100>=low*108:state=1
        else:continue
        confirmations[i]=state
        high=low=v
    for j,q in enumerate(e):
        i=ix[q['observed']]
        assert i==base+j*3
        last=max(k for k in confirmations if k<=i)
        assert int(q['phase'])==confirmations[last] and q['phase_confirmed']==str(d[last])
        assert int(q['lag'])==int(p[i-3]<p[i-2]>p[i-1]<p[i])
        if i+3<len(d):
            assert int(q['y'])==int(p[i+3]>p[i]) and q['mature_ET']==str(d[i+3])+'T20:00'
        else:assert not q['y'] and not q['mature_ET']
    scores={}
    for r in read('results'):
        if r['status']!='close_only':
            assert not r['brier']
            continue
        k=r['arm']
        scores[k]=math.fsum((float(q[k])-int(q['y']))**2 for q in e[:-1])/(len(e)-1)
        assert abs(scores[k]-float(r['brier']))<1e-12
    for r in read('trials'):
        if r['gain']:assert abs(scores[r['ref']]-scores[r['arm']]-float(r['gain']))<1e-12
    # Independent first fold: dictionaries of calendar endpoints and Newton solver.
    f=[];y=[]
    for i in range(base%3,base+1,3):
        if d[i].year<1959 or (i!=base and i+3>=base):continue
        if i!=base and d[i+3].year>=1980:continue
        weeks={};months={}
        for j in range(i):
            if d[j].month!=d[i].month or d[j].year!=d[i].year:
                months[d[j].strftime('%Y-%m')]=prices[j]
            if d[j].isocalendar()[:2]!=d[i].isocalendar()[:2]:
                weeks[d[j].isocalendar()[:2]]=prices[j]
        m=list(months.values());w=list(weeks.values())
        f.append([prices[i]/prices[:i+1].max()-1,math.log(m[-1]/m[-13]),
           np.std(np.log(prices[i-20:i+1]/prices[i-21:i]),ddof=1)*math.sqrt(252),
           m[-1]>np.mean(m[-10:]),w[-1]>np.mean(w[-39:])])
        if i!=base:y.append(int(p[i+3]>p[i]))
    assert len(y)==1755 and abs(sum(y)/len(y)-float(e[0]['B0']))<1e-12
    f=np.array(f)
    a=np.column_stack([np.ones(len(f)),(f-f[:-1].mean(0))/f[:-1].std(0)])
    t=a[:-1];beta=np.zeros(6)
    reg=np.diag([0]+[.2]*5)
    for _ in range(10):
        prob=expit(t@beta)
        h=(t.T*(prob*(1-prob)))@t/len(y)+reg
        beta-=np.linalg.solve(h,t.T@(prob-y)/len(y)+reg@beta)
    assert abs(expit(a[-1]@beta)-float(e[0]['B1']))<1e-6
    print('Verified closes, clock, lag signs, outcomes, scores, gains, first B0 and B1')
if __name__=='__main__':check(sys.stdin.buffer.read(),Path(sys.argv[1]))
