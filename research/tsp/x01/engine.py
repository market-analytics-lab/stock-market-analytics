"""One unit, zero flows. Calendar boundaries are input, never derived from future prices."""
import numpy as np
from bisect import bisect_left,bisect_right

OPEN={'Equity':1.,'Bills':0.,'B80':.8,'B60':.6,'B50':.5,'X-B10':.8,'X-F39':.8}
TACT=list(OPEN)[-2:]

def calendar(d):
    if d!=sorted(set(d)):
        raise ValueError('unordered')
    def ends(key):
        return [i for i in range(len(d)-1) if key(d[i])!=key(d[i+1])]
    # Only callers with known complete final month may add the closing value to metrics.
    return ends(lambda t:(t.year,t.month)),ends(lambda t:t.isocalendar()[:2])

def decisions(d,level,ends,n):
    out=[]
    for j in range(n-1,len(ends)):
        i=ends[j]
        if i>=len(level):break
        avg=level[ends[j+1-n:j+1]].mean()
        target=(1. if level[i]>avg else 0.) if n==10 else (.4 if level[i]<avg else 1.)
        out.append((i,target))
    return out

def plan(d,marks):
    if not np.isfinite(marks).all() or np.any(marks<=0):raise ValueError('invalid mark')
    mo,wk=calendar(d)
    return mo+[len(d)-1],dict(zip(TACT,[decisions(d,marks,mo,10),decisions(d,marks,wk,39)]))

def orders(k,d,ends,sig,start,stop,lag=0):
    if lag not in range(4):raise ValueError('lag')
    result=[]
    if k in TACT:
        prev=jan=None
        rows=sig[k]
        for i,p in rows[bisect_right(rows,(start,2)):]:
            if i>=stop:break
            reset=k=='X-F39' and d[i].month==1 and d[i].year!=jan
            if reset:jan=d[i].year
            if p!=prev or reset:
                result.append((i,i+1+lag,p))
            prev=p
    elif k not in ('Equity','Bills'):
        result=[(i,i+1+lag,OPEN[k]) for i in ends if start<i<stop and d[i].month==12]
    return result

def replay(ret,k,start,stop,orders,bps=0):
    """Returns close wealth, post-trade risk weight and (signal,fill,target,turn) ledger."""
    eq=OPEN[k]
    rf=1-eq
    wealth=np.empty(stop-start+1)
    weight=np.empty_like(wealth)
    wealth[0],weight[0]=1.,eq
    j=0
    book=[]
    for i in range(start+1,stop+1):
        eq*=1+ret[i,0]
        rf*=1+ret[i,1]
        total=eq+rf
        if j<len(orders) and i==orders[j][1]:
            s,t,p=orders[j]
            if not start<s<t or not 0<=p<=1:raise ValueError('order')
            turn=abs(eq/total-p)
            total*=1-turn*bps/10000
            eq,rf=total*p,total*(1-p)
            book.append((s,t,p,turn))
            j+=1
        wealth[i-start]=total
        weight[i-start]=eq/total
    if j<len(orders) and orders[j][1]<=stop:raise ValueError('unprocessed')
    if not np.isfinite(wealth).all() or min(wealth)<=0 or np.any((weight<0)|(weight>1)):
        raise ValueError('account')
    return wealth,weight,book

def terminal(index,k,start,stop,orders):
    # Independent share calculation for fresh zero-cost restarts
    q=np.array([OPEN[k],1-OPEN[k]])/index[start]
    for s,t,p in orders:
        if t>stop:break
        q=(q@index[t])*np.array([p,1-p])/index[t]
    return float(q@index[stop])

def depth(v):
    return 1-v/np.maximum.accumulate(v)

def ratio(a,b):
    return float(a/b) if b else None

def measures(d,v,w,book,me,bills,equity,infl):
    n=len(me)-1
    logs=np.diff(np.log(v[me]))
    up=equity>0
    rebound=up & (depth(np.exp(np.r_[0,equity.cumsum()]))[:-1]>0)
    daily=depth(v)
    trough=int(np.argmax(daily))
    peak=int(np.argmax(v[:trough+1]))
    peaks=np.flatnonzero(daily==0)
    after=peaks[peaks>trough]
    recovered=int(after[0]) if len(after) else None
    if not daily.max():recovered=0
    excess=np.expm1(logs)-np.expm1(bills)
    cagr=v[-1]**(12/n)-1
    rms=np.sqrt(np.mean(depth(v[me])[1:]**2))
    return dict(wealth=v[-1],real_wealth=v[-1]/infl,cagr=cagr,real_cagr=(v[-1]/infl)**(12/n)-1,
      max_dd=daily.max(),rms_depth=rms,peak=d[peak],trough=d[trough],
      recovery=d[recovered] if recovered is not None else None,
      recovery_sessions=(len(v)-1 if recovered is None else recovered)-peak,
      longest=max([0]+[int(j-i) for i,j in zip(peaks,np.r_[peaks[1:],len(v)-1]) if j-i>1]),
      upside=ratio(logs[up].sum(),equity[up].sum()),downside=ratio(logs[~up].sum(),equity[~up].sum()),
      rebound=ratio(logs[rebound].sum(),equity[rebound].sum()),mean_equity=w[:-1].mean(),
      orders=len(book),moves=sum(turn>1e-12 for *_,turn in book),turnover=sum(b[3] for b in book),
      vol=np.expm1(logs).std(ddof=1)*np.sqrt(12),sharpe=ratio(excess.mean()*np.sqrt(12),excess.std(ddof=1)),
      sortino=ratio(excess.mean()*np.sqrt(12),np.sqrt(np.mean(np.minimum(excess,0)**2))),
      calmar=ratio(cagr,daily.max()),worst_year=np.expm1(logs.reshape(-1,12).sum(1)).min())

def episodes(d,book,v,eq,start,end,me):
    """Absolute indices. Each open spell counts once, including January defensive resets."""
    spans=[]
    for s,i,p,_ in book:
        if p<1 and (not spans or spans[-1][2] is not None):
            spans.append([s,i,None])
        if p==1 and spans and spans[-1][2] is None:
            spans[-1][2]=i
    groups=[]
    rows=[]
    def loss(i):
        if i is None or i+63>end:return None
        return float(eq[i+1:i+64].min()/eq[i]-1)
    for s,i,z in spans:
        j=z or end
        high=eq[start:i+1].max()
        a=start+np.flatnonzero(eq[start:i+1]==high)[-1]
        rec=np.flatnonzero(eq[i:]>=high)
        b=max(j,i+int(rec[0]) if len(rec) else end)
        left=bisect_right(me,a)-1
        right=bisect_left(me,b)
        if not groups or left>=groups[-1][1]:
            groups.append([left,right,[]])
        groups[-1][1]=max(groups[-1][1],right)
        groups[-1][2].append((i,j))
        idx=np.array([i]+[t for t in me if i<t<j]+[j])
        x=np.diff(np.log(eq[idx]))
        y=np.diff(np.log(v[idx-start]))
        down=loss(i)
        early=loss(z)
        bottom=i+int(eq[i:j+1].argmin())
        rows.append(dict(cluster=len(groups),signal=d[s],exit=d[i],restore=d[z] if z else None,
             sessions=j-i,censored=z is None,whipsaw=j-i<=21 if z or j-i>21 else None,
             false_exit=down>-.10 if down is not None else None,
             premature=early<=-.10 if early is not None else None,low=d[bottom],
             recovery_to_fill=eq[j]/eq[bottom]-1 if z else None,lag_sessions=j-bottom if z else None,
             avoided_log=(y-x)[x<0].sum(),missed_log=(x-y)[x>0].sum(),flat_log=(y-x)[x==0].sum(),net_log=(y-x).sum()))
    return rows,groups
