"""Single-writer offline rehearsal. Never connects to markets."""
import hashlib,json,os,fcntl,math
from datetime import date,datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from decimal import Decimal
from pathlib import Path
from tsp_research.policy import Frame
import numpy as np
from engine import replay

TZ=ZoneInfo('America/New_York')
def stamp(d,h=16,m=0):
    return datetime(d.year,d.month,d.day,h,m,tzinfo=TZ).astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def raw(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(raw(x)).hexdigest()
def check(ok):
    if not ok:raise ValueError('integrity or eligibility failure')

class Journal:
    def __init__(self,path,days,anchor=None):
        self.days=days=tuple(days)
        check(len(days)>1 and sorted(set(days))==list(days) and all(d.weekday()<5 for d in days))
        self.path=Path(path)
        self._log={}
        self.tip='0'*64
        self.size=0
        self.fd=self.path.open('a+b')
        try:
            fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.fd.seek(0)
            for line in self.fd:
                r=json.loads(line)
                check(raw(r)+b'\n'==line)
                h=r.pop('hash')
                check(h==digest(r) and r['previous']==self.tip)
                self._accept(r,h,False)
                self.size+=len(line)
            if anchor:check(anchor==self.tip)
            if not self._log:self._add('header','calendar',stamp(days[0],0),days=list(map(str,days)),zone=str(TZ))
            check(self._log['calendar']['days']==list(map(str,days)))
        except Exception:
            self.close()
            raise
    def close(self):self.fd.close()
    def rows(self,kind):return [dict(v) if kind=='receipt' else json.loads(raw(v)) for v in self._log.values() if v['kind']==kind]
    def _accept(self,r,h,write):
        check(r['id'] not in self._log and r['schema']==1 and r['mode']=='synthetic')
        check(not self._log or r['utc']>=next(reversed(self._log.values()))['utc'])
        r['hash']=h
        if write:
            check(os.fstat(self.fd.fileno()).st_size==self.size)
            self.size+=self.fd.write(raw(r)+b'\n')
            self.fd.flush()
            os.fsync(self.fd.fileno())
        self.tip=h
        self._log[r['id']]=r
    def _add(self,kind,key,utc,**fields):
        r=dict(schema=1,mode='synthetic',kind=kind,id=key,utc=utc,previous=self.tip,**fields)
        self._accept(r,digest(r),True)
    def receive(self,d,utc,values,release='initial'):
        check(d in self.days and stamp(d)<=utc and datetime.strptime(utc,'%Y-%m-%dT%H:%M:%SZ').strftime('%Y-%m-%dT%H:%M:%SZ')==utc)
        check(isinstance(release,str) and release and len(values)==3 and all(type(x) in (float,int) and math.isfinite(x) and x>0 for x in values))
        old=[q for q in self.rows('receipt') if q['day']==str(d)]
        data=dict(day=str(d),observed=stamp(d),source='fixture',release=release,spx=values[0],equity=values[1],bill=values[2])
        self._add('receipt',str(d)+'/'+release,utc,**data,source_hash=digest(data),revises=old[-1]['id'] if old else None)
    def issue(self,i,model,version='v1'):
        check(model in ('P1','B10') and version in ('v1','v2') and 0<=i<len(self.days)-1)
        d=self.days[i]
        weekly=model=='P1'
        period=lambda t:t.isocalendar()[:2] if weekly else (t.year,t.month)
        ends=[j for j in range(i+1) if period(self.days[j])!=period(self.days[j+1])]
        check(ends and ends[-1]==i)
        n=39 if weekly else 10
        prefix=model+'/'+version+'/'
        key=prefix+str(d)
        prev=[r for r in self.rows('signal') if r['id'].startswith(prefix)]
        if prev:check(len(ends)>1 and prev[-1]['day']==str(self.days[ends[-2]]))
        marks={r['day']:r for r in self.rows('receipt') if r['utc']<=stamp(d,20)}
        bars=[marks.get(str(self.days[j])) for j in ends[-n:]]
        ids=[x and x['id'] for x in bars]
        prior=[r for r in prev if r['target'] is not None]
        last=prior[-1] if prior else None
        review=weekly and last and last['target']==40 and last['spell'] and last['first_fill']<str(d) and not any(q['clock']=='review' and q['spell']==last['spell'] for q in prev)
        fields=dict(model=model,version=version,params='PV1.1',day=str(d),generated=stamp(d,20),
            inputs=ids,probability=None,first_fill=str(self.days[i+1]),constraint='next synthetic close only',
            target=None,order=None,clock=None,spell=None,expected=None,mean=None,deposit=None,status='abstain',maturity=None,horizon=None)
        if len(ids)==n and all(ids):
            xs=tuple(Decimal(str(r['spx'])) for r in bars)
            diff=Frame(str(d),xs[-1],None,weekly,not weekly,xs, xs).trend(n,weekly)
            p=(40 if diff<0 else 100) if weekly else (100 if diff>0 else 0)
            change=not last or last['target']!=p
            reset=weekly and d.month==1 and not any(q['day'][:7]==str(d)[:7] for q in prior)
            clock='review' if review else 'exit' if change and p<100 else None
            fields.update(target=p,order=p if change or reset else None,deposit=80 if weekly else p,
                          mean=str(sum(xs)/n),close=str(xs[-1]),status='state',clock=clock,
                          spell=key if clock=='exit' else last['spell'] if last and (review or p<100) else None)
            if clock:
                end=self.days[i+64] if i+64<len(self.days) else None
                fields.update(horizon=63,maturity=str(end) if end else None,status='pending' if end else 'censored',
                              expected='equity>bills' if review else 'equity<bills')
        elif review:fields.update(clock='review',spell=last['spell'],status='unavailable')
        self._add('signal',key,stamp(d,20,1),**fields)
    def originals(self):
        return {r['day']:r for r in self.rows('receipt') if not r['revises']}
    def verify(self,key,day):
        r=self._log[key]
        check(r['status']=='pending' and day in self.days and str(day)>=r['maturity'])
        i=self.days.index(date.fromisoformat(r['first_fill']))
        marks=self.originals()
        z=[marks.get(str(t)) for t in self.days[i:i+64]]
        end=stamp(date.fromisoformat(r['maturity']),20)
        out=dict(status='unavailable',origin=key)
        if all(t and t['utc']<=end for t in z):
            x=np.array([[t['equity'],t['bill']] for t in z])
            e,b=x[-1]/x[0]-1
            u=x[:,0]
            out.update(status='mature',excess=float(e-b),up=bool(e>0),event=bool(e>b if r['clock']=='review' else e<b),
                loss=float(1-min(u)/u[0]),drawdown=float(max(1-u/np.maximum.accumulate(u))),receipts=[q['id'] for q in z])
        self._add('verification','result/'+key,stamp(day,20,2),**out)
    def paper(self,model,version,day):
        check(model in ('B10','P1','Equity','Bills','B80') and version in ('v1','v2'))
        days=self.days[:self.days.index(day)+1]
        marks=self.originals()
        bars=[marks.get(str(d)) for d in days]
        check(all(q and q['utc']<=stamp(d,20) for q,d in zip(bars,days)))
        x=np.array([[v['equity'],v['bill']] for v in bars])
        ret=np.vstack(([0,0],x[1:]/x[:-1]-1))
        orders=[]
        if model=='B80':
            orders=[(j,j+1,.8) for j,d in enumerate(days[:-1]) if d.year!=days[j+1].year]
        for r in self.rows('signal'):
            if (r['model'],r['version'])==(model,version) and r['order'] is not None and r['first_fill']<=str(day):
                i=days.index(date.fromisoformat(r['first_fill']))
                orders.append((i-1,i,r['order']/100))
        v,w,book=replay(ret,{'B10':'X-B10','P1':'X-F39'}.get(model,model),0,len(days)-1,orders)
        delta=np.diff(np.log(v))-np.diff(np.log(x[:,0]))
        self._add('paper',f'paper/{model}/{version}/{day}',stamp(day,20,3),wealth=float(v[-1]),
          equity_gap=float(v[-1]-x[-1,0]/x[0,0]),mean_weight=float(w[:-1].mean()),moves=len(book),
          down_log=float(delta[ret[1:,0]<0].sum()),up_cost_log=float(-delta[ret[1:,0]>0].sum()),
          fills=[[str(days[i]),p] for s,i,p,t in book])

def support(log,model,version,clock):
    results={q['origin']:q for q in log.rows('verification') if q['status']=='mature'}
    groups=[]
    edge=''
    for q in log.rows('signal'):
        if (q['model'],q['version'])!=(model,version) or not q['clock']:continue
        if q['first_fill']>edge:groups.append(set())
        edge=max(edge,q['maturity'] or str(log.days[-1]))
        if q['clock']==clock and q['id'] in results:groups[-1].add(results[q['id']]['event'])
    counts=[sum(k in g for g in groups) for k in [False,True]]
    return dict(groups=sum(bool(g) for g in groups),class_groups=counts,minimum_met=min(counts)>=20,inference=False)

def probability(y,p,ref,threshold):
    check(len(y)==len(p)==len(ref)>0 and all(t in (0,1) for t in y) and all(0<=x<=1 for x in [*p,*ref,threshold]))
    ratio=lambda a,b:a/b if b else None
    mean=lambda x:ratio(sum(x),len(x))
    bs=lambda a:mean([(v-t)**2 for t,v in zip(y,a)])
    hits=sum(t for t,v in zip(y,p) if v>=threshold)
    alerts=sum(v>=threshold for v in p)
    pos=[v for t,v in zip(y,p) if t]
    neg=[v for t,v in zip(y,p) if not t]
    return dict(brier=bs(p),skill=1-bs(p)/bs(ref) if bs(ref) else None,prevalence=mean(y),
      precision=ratio(hits,alerts),detection=ratio(hits,sum(y)),far=ratio(alerts-hits,alerts),
      auc=mean([float(v>w)+.5*(v==w) for v in pos for w in neg]),
      calibration=[(len(a),mean([v for t,v in a]),mean([t for t,v in a]))
                   for a in [[(t,v) for t,v in zip(y,p) if (v>=threshold)==b] for b in [False,True]]])

def synthetic_interval(blocks,length):
    """Synthetic grouped prevalence rehearsal only. No authorization for inference."""
    check(length in (3,6) and all(len(b)>0 and set(b)<={0,1} for b in blocks))
    if min(sum(k in b for b in blocks) for k in (0,1))<20:return None
    rng=np.random.Generator(np.random.PCG64(20261212))
    n=len(blocks)
    wins=np.array([sum(b) for b in blocks])
    counts=np.array(list(map(len,blocks)))
    values=[]
    for start in range(0,9999,250):
        m=min(250,9999-start)
        idx=rng.integers(n,size=(m,math.ceil(n/length),1))
        z=((idx+np.arange(length))%n).reshape(m,-1)[:,:n]
        values.extend(wins[z].sum(1)/counts[z].sum(1))
    return np.percentile(values,[2.5,97.5]).tolist()
