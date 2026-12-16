"""PV3 synthetic-only gateway. No raw append or external data path."""
import base64
import json
import math
import os
import secrets
import sqlite3
import tempfile
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

from journal import Journal, stamp, raw, digest
from reliability import sha, inspect, require, parse, session, exclusive

EMPTY = 'genesis-only'
POINTS = ('begin','journal.partial','journal.before_sync','journal.after_sync',
          'manifest.partial','manifest.before_sync','manifest.after_sync',
          'directory.before_sync','directory.after_sync','renamed',
          'parent.before_sync','parent.after_sync','validated','reserved','backup',
          'head','before_commit','after_commit')


def unique_fields(pairs):
    fields=dict(pairs)
    require(len(fields)==len(pairs),'duplicate provider field')
    return fields


def noop(point):
    pass


def sync_dir(folder, name, inject):
    fd = os.open(folder, os.O_DIRECTORY)
    try:
        inject(name+'.before_sync')
        os.fsync(fd)
        inject(name+'.after_sync')
    finally:
        os.close(fd)


def stage_file(folder, name, data, inject):
    with (folder/name).open('xb', buffering=0) as f:
        k = len(data)//2
        require(f.write(data[:k]) == k, 'short write')
        inject(name+'.partial')
        require(f.write(data[k:]) == len(data)-k, 'short write')
        os.fchmod(f.fileno(), 0o400)
        inject(name+'.before_sync')
        os.fsync(f.fileno())
        inject(name+'.after_sync')


def describe(data, generation, parent, epoch, at, calendar):
    count, tip = inspect(data)
    return dict(schema=3, generation=generation, previous=parent, epoch=epoch,
                submitted=at, schedule=calendar, sha256=sha(data),
                size=len(data), rows=count, tip=tip)


class Gate:
    """Private, single-host simulation. Clock and hooks belong to the harness."""
    def __init__(self, root, now, schedule, closures=None, inject=noop):
        self.root=Path(root)
        self.local=self.root/'generations'
        self.db=self.root/'custody'/'authority.db'
        self.now=now
        self.schedule=dict(schedule)
        self.days=sorted(schedule)
        self.closures=dict(closures or {})
        self.inject=inject
        require(len(schedule)>1 and all(t.weekday()<5 and schedule[t] in (13,16)
                for t in schedule),'invalid scheduled sessions')
        self.calendar=digest([(str(t),schedule[t]) for t in self.days])

    def create(self):
        self.root.mkdir(mode=0o700)
        self.local.mkdir(mode=0o700)
        self.db.parent.mkdir(mode=0o700)
        with self._transaction(create=True) as db:
            db.execute('CREATE TABLE control(id INTEGER PRIMARY KEY, head TEXT, epoch INTEGER, owner TEXT, expires TEXT, high TEXT, calendar TEXT)')
            db.execute('INSERT INTO control VALUES(1,?,0,"","","",?)',(EMPTY,self.calendar))
            db.execute('CREATE TABLE history(n INTEGER PRIMARY KEY, receipt TEXT UNIQUE, manifest BLOB, backup BLOB, folder TEXT)')
        sync_dir(self.db.parent,'init',noop)
        sync_dir(self.root,'init',noop)

    @contextmanager
    def _transaction(self,create=False):
        db=sqlite3.connect(self.db.resolve().as_uri()+('?mode=rwc' if create else '?mode=rw'),
                           uri=True,isolation_level=None,timeout=5)
        try:
            db.execute('PRAGMA synchronous=FULL')
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        finally:
            db.close()  # any uncommitted changes roll back

    def _state(self,db):
        row=db.execute('SELECT head,epoch,owner,expires,high,calendar FROM control WHERE id=1').fetchone()
        require(row and row[-1]==self.calendar,'authority or schedule mismatch')
        return row[:-1]

    def lease(self,seconds):
        require(type(seconds) is int and seconds>0,'duration')
        with self._transaction() as db:
            _,epoch,_,until,high=self._state(db)
            t=self.now()
            end=(parse(t)+timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%SZ')
            require(t>=max(until,high),'busy or clock regression')
            secret=secrets.token_hex(24)
            db.execute('UPDATE control SET epoch=?,owner=?,expires=?,high=? WHERE id=1',
                       (epoch+1,sha(secret.encode()),end,t))
            return (epoch+1,secret)

    def _guard(self,db,token,pin):
        head,epoch,owner,until,high=self._state(db)
        t=self.now()
        parse(t)
        require(head==pin and bool(pin),'stale or missing pin')
        require(epoch==token[0] and secrets.compare_digest(owner,sha(token[1].encode())),'stale fence')
        require(high<=t<until,'expired or regressed')
        return t

    def _history(self,db,pin,local=True):
        require(pin and self._state(db)[0]==pin,'untrusted head')
        last,prev,n=b'',EMPTY,0
        for i,h,meta,data,key in db.execute('SELECT * FROM history ORDER BY n'):
            q=json.loads(meta)
            require(i==n+1 and data.startswith(last) and data!=last,'history gap')
            require(meta==raw(describe(data,i,prev,q['epoch'],q['submitted'],self.calendar))
                    and sha(meta)==h,'custody mismatch')
            if local:
                self._compare(key,meta,data)
            last,prev,n=data,h,i
        require(prev==pin,'missing latest generation')
        return n,last

    def _compare(self,key,meta,data):
        p=self.local/key
        require((p/'manifest').read_bytes()==meta and (p/'journal').read_bytes()==data,
                'local copy mismatch')

    def read(self,pin):
        with self._transaction() as db:
            return self._history(db,pin)[1]

    def recover(self,pin,destination):
        with self._transaction() as db:
            n,data=self._history(db,pin,False)
            require(n,'no accepted bytes')
            exclusive(destination,data)
            require(destination.read_bytes()==data,'recovery failed')
            return inspect(data)

    def _stage(self,data,meta):
        folder=Path(tempfile.mkdtemp(dir=self.local,prefix='pending-'))
        stage_file(folder,'journal',data,self.inject)
        stage_file(folder,'manifest',meta,self.inject)
        sync_dir(folder,'directory',self.inject)
        dest=self.local/('local-'+secrets.token_hex(16))
        folder.rename(dest)
        self.inject('renamed')
        sync_dir(self.local,'parent',self.inject)
        self._compare(dest.name,meta,data)
        self.inject('validated')
        return dest.name

    def commit(self,token,pin,request):
        with self._transaction() as db:
            first=self._guard(db,token,pin)
            n,prior=self._history(db,pin)
        self.inject('begin')
        with tempfile.TemporaryDirectory(dir=self.root) as td:
            path=Path(td)/'working'
            if prior:path.write_bytes(prior)
            j=Journal(path,self.days)
            try:
                status,deadline=self._apply(j,request,first)
            finally:j.close()
            data=path.read_bytes()
        if data==prior:return pin,'duplicate'
        require(data.startswith(prior),'changed history')
        meta=raw(describe(data,n+1,pin,token[0],first,self.calendar))
        receipt=sha(meta)
        key=self._stage(data,meta)
        with self._transaction() as db:
            self.inject('reserved')
            self._guard(db,token,pin)
            self._history(db,pin)
            self._compare(key,meta,data)
            db.execute('INSERT INTO history VALUES(?,?,?,?,?)',(n+1,receipt,meta,data,key))
            self.inject('backup')
            changed=db.execute('UPDATE control SET head=? WHERE id=1 AND head=? AND epoch=?',
                               (receipt,pin,token[0]))
            require(changed.rowcount==1,'lost ownership')
            self.inject('head')
            self.inject('before_commit')
            final=self._guard(db,token,receipt)
            require(first<=final and (not deadline or final==deadline),'deadline changed')
            db.execute('UPDATE control SET high=? WHERE id=1',(final,))
        self.inject('after_commit')
        return receipt,status

    def _apply(self,j,request,at):
        kind,d,*args=request
        require(d in self.schedule,'not scheduled')
        state=session(d,at,self.schedule,self.closures)
        if kind=='receive':
            release,body=args
            require(type(body) is bytes and type(release) is str and release,'bad envelope')
            key=str(d)+'/'+release
            attempt='attempt/'+key+'/'+at
            if attempt in j._log:
                require(j._log[attempt]['body_hash']==sha(body),'conflicting attempt')
                return 'duplicate',None
            validity='missing' if not body else 'invalid'
            try:
                q=json.loads(body,object_pairs_hook=unique_fields)
                vals=[q[x] for x in ('spx','equity','bill')]
                if q['date']!=str(d):validity='stale'
                elif state in ('closed','open'):validity='ineligible'
                elif all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in vals):
                    old=j._log.get(key)
                    validity=('duplicate' if old['body_hash']==sha(body) else 'conflict') if old else (
                        'late' if at>stamp(d,20) else 'valid')
            except (KeyError,ValueError,TypeError,OverflowError):pass
            j._add('attempt',attempt,at,day=str(d),release=release,validation=validity,
                   body_hash=sha(body),raw64=base64.b64encode(body).decode(),source='synthetic')
            if validity in ('valid','late'):
                previous=[r['id'] for r in j.rows('receipt') if r['day']==str(d)]
                j._add('receipt',key,at,day=str(d),observed=stamp(d,self.schedule[d]),
                       source='synthetic',release=release,spx=vals[0],equity=vals[1],bill=vals[2],
                       body_hash=sha(body),source_hash=sha(body),revises=previous[-1] if previous else None)
            return validity,None
        model,version=args
        require(kind in ('prepare','issue') and model in ('P1','B10') and version in ('v1','v2'),'registry')
        prefix=model+'/'+version+'/'
        origin=prefix+str(d)
        prep='prepare/'+origin
        if origin in j._log or (kind=='prepare' and prep in j._log):return 'duplicate',None
        due=stamp(d,20,int(kind=='issue'))
        require(at>=due,'too early')
        known={str(t):ts for t,ts in self.closures.items() if parse(ts)<=parse(at)}
        def miss(why):
            j._add('miss',origin,at,model=model,version=version,day=str(d),status='unavailable',
                   reason=why,notices=known)
            return 'unavailable',None
        if at!=due:return miss('late '+kind)
        if not isinstance(state,tuple):return miss(state)
        require(state[int(model=='B10')],'incomplete period')
        if any(q['validation']=='conflict' for q in j.rows('attempt')):return miss('conflict')
        if any(q['id'].startswith(prefix) for q in j.rows('miss')):return miss('unreconciled')
        if kind=='issue':
            prior=j._log.get(prep)
            if not prior or prior['notices']!=known:return miss('missing preparation or calendar changed')
            if prior['cutoff_receipts']!=[r['id'] for r in j.rows('receipt') if r['utc']<=stamp(d,20)]:
                return miss('cutoff snapshot changed')
            fields=prior['fields']
            j._add('signal',origin,at,prepared=prep,**fields)
            return fields['status'],due
        # Evaluate the frozen rule on a private in-memory projection. No issuance until second gate.
        class Preview:
            days=tuple(t for t in self.days if str(t) not in known)
            rows=j.rows
            def _add(obj,k,identifier,utc,**fields):
                require(identifier==origin and utc==stamp(d,20,1),'projection')
                obj.fields=fields
        view=Preview()
        Journal.issue(view,view.days.index(d),model,version)
        j._add('prepare',prep,at,fields=view.fields,notices=known,
               cutoff_receipts=[r['id'] for r in j.rows('receipt') if r['utc']<=at])
        return 'prepared',due
