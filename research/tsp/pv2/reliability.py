"""Offline Linux rehearsal only. Custodian is simulated, not a trust service."""
from journal import Journal,stamp,raw,digest,TZ
from datetime import datetime,date
from pathlib import Path
import os,fcntl,hashlib,json,math,base64
from contextlib import contextmanager

def require(ok,why):
    if not ok:raise ValueError(why)
def sha(data):return hashlib.sha256(data).hexdigest()
def parse(t):
    d=datetime.strptime(t,'%Y-%m-%dT%H:%M:%SZ')
    require(d.strftime('%Y-%m-%dT%H:%M:%SZ')==t,'UTC')
    return d

def inspect(data):
    tip='0'*64
    seen=set()
    clock=''
    for line in data.splitlines(True):
        q=json.loads(line)
        require(raw(q)+b'\n'==line and q['mode']=='synthetic' and q['schema']==1,'format')
        require(q['id'] not in seen and q['utc']>=clock,'order')
        parse(q['utc'])
        require(seen or q['kind']=='header','missing header')
        h=q.pop('hash')
        require(q['previous']==tip and digest(q)==h,'chain')
        tip=h
        seen.add(q['id'])
        clock=q['utc']
    require(seen,'empty')
    return len(seen),tip

def exclusive(path,data):
    with path.open('xb') as f:
        require(f.write(data)==len(data),'short write')
        f.flush()
        os.fsync(f.fileno())
    fd=os.open(path.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

@contextmanager
def locked(path):
    with path.open('rb') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield f.read()

def seal(data,n,prev):
    count,tip=inspect(data)
    return dict(journal='fixture-A',generation=n,previous=prev,bytes=len(data),
                rows=count,tip=tip,sha256=sha(data))

def validate(store,pin):
    require(pin and store.is_dir(),'missing independent head')
    files=list(store.iterdir())
    require(len(files)>0 and len(files)%2==0,'partial checkpoint')
    last=b''
    h=None
    for i in range(1,len(files)//2+1):
        data=(store/f'{i}.backup').read_bytes()
        require(data.startswith(last) and data!=last,'prefix')
        item=seal(data,i,h)
        require((store/f'{i}.seal').read_bytes()==raw(item),'anchor mismatch')
        last,h=data,digest(item)
    require(pin==h,'head mismatch')
    return last

def checkpoint(path,store,pin):
    with locked(path) as data:
        old=validate(store,pin) if pin is not None else b''
        require(pin is not None or not list(store.iterdir()),'bootstrap only')
        if data==old and old:return pin
        require(data.startswith(old),'rewritten prefix')
        i=len(list(store.iterdir()))//2+1
        item=seal(data,i,pin)
        exclusive(store/f'{i}.backup',data)
        exclusive(store/f'{i}.seal',raw(item))
        return digest(item)

def audit(path,store,pin):
    with locked(path) as data:
        require(data==validate(store,pin),'content mismatch')
        return inspect(data)

def recover(path,store,pin,dest):
    with locked(path) as suspect:
        trusted=validate(store,pin)
        exclusive(dest,trusted)
        count,tip=audit(dest,store,pin)
        return dict(suspect=sha(suspect),restored=sha(trusted),rows=count,tip=tip)

def session(d,asof,schedule,closures):
    parse(asof)
    active=sorted(t for t in schedule if t.weekday()<5 and
                  (t not in closures or parse(closures[t])>parse(asof)))
    if d not in active:return 'closed'
    require(schedule[d] in (13,16),'close')
    if asof<stamp(d,schedule[d]):return 'open'
    k=active.index(d)
    if k+1==len(active):return 'no-successor'
    t=active[k+1]
    return (d.isocalendar()[:2]!=t.isocalendar()[:2],d.month!=t.month)

def ingest(j,d,utc,body,release='initial',error=None):
    parse(utc)
    require(d in j.days and isinstance(body,bytes) and isinstance(release,str) and release,'contract')
    key='attempt/'+str(d)+'/'+release+'/'+utc
    record=dict(source='fixture',day=str(d),release=release,raw_hash=sha(body),
                raw64=base64.b64encode(body).decode(),error=error)
    if key in j._log:
        a=j._log[key]
        require(all(a[k]==v for k,v in record.items()),'conflicting retry')
        status=a['validation']
    else:
        status='provider-error' if error else 'missing' if not body else 'invalid'
        if body and not error:
            try:
                q=json.loads(body)
                vals=[q[k] for k in ('spx','equity','bill')]
                if q['date']!=str(d):status='stale'
                elif utc>=stamp(d) and all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in vals):
                    record.update(parsed=vals,observed=stamp(d))
                    old=j._log.get(str(d)+'/'+release)
                    status=('duplicate' if [old[k] for k in ('spx','equity','bill')]==vals else 'conflict') if old else ('late' if utc>stamp(d,20) else 'valid')
            except (KeyError,ValueError,TypeError,OverflowError):pass
        j._add('attempt',key,utc,validation=status,**record)
    if status in ('valid','late') and str(d)+'/'+release not in j._log:
        j.receive(d,utc,j._log[key]['parsed'],release)
    return status

def issue(j,i,m,now,v='v1'):
    parse(now)
    d=j.days[i]
    key=f'{m}/{v}/{d}'
    if key in j._log:return 'duplicate'
    require(m in ('B10','P1') and v in ('v1','v2') and i>=0,'registry')
    require(now>=stamp(d,20,1),'early')
    if any(q['validation']=='conflict' for q in j.rows('attempt')):
        j._add('miss',key,now,status='unavailable',model=m,version=v,day=str(d),reason='release conflict')
        return 'unavailable'
    if now!=stamp(d,20,1) or i+1==len(j.days):
        j._add('miss',key,now,status='unavailable',model=m,version=v,day=str(d),reason='deadline or successor')
        return 'unavailable'
    require(not any(q['id'].startswith(m+'/'+v+'/') for q in j.rows('miss')),'reconcile missed state')
    j.issue(i,m,v)
    return j._log[key]['status']

def verify(j,key,d):
    if 'result/'+key in j._log:return 'duplicate'
    j.verify(key,d)
    return j._log['result/'+key]['status']
