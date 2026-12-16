import multiprocessing as mp
import subprocess
import tempfile
import unittest
from datetime import date,timedelta
from unittest.mock import patch
from gate import *
from demo import DAYS

CTX=mp.get_context('fork')
D=DAYS[0]
BASE={d:16 for d in DAYS}
def feed(d,x=100,release='a'):
    return ('receive',d,release,raw(dict(date=str(d),spx=x,equity=100,bill=100)))
def point(d,h=17,m=0):return stamp(d,h,m)
def kill(root,lease,pin,step):
    def fault(hit):
        if hit==step:os._exit(71)
    Gate(root,lambda:point(D,18),BASE,inject=fault).commit(lease,pin,feed(D,90,'b'))
def racing(root,t,p,ready,go,out):
    def wait(hit):
        if hit=='validated':
            ready.put(1)
            if not go.wait(10):raise RuntimeError('timeout')
    g=Gate(root,lambda:point(D,18),BASE,inject=wait)
    try:out.put(g.commit(t,p,feed(D,90,'b'))[0])
    except ValueError as e:out.put(str(e))

class Test(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.clock=point(D)
        self.g=self.fresh('normal')
        self.t=self.g.lease(7200)
        self.pin,_=self.g.commit(self.t,EMPTY,feed(D))
        self.old=self.g.read(self.pin)
        self.req=feed(D,90,'b')
        self.clock=point(D,18)
    def fresh(self,name,s=BASE,c=None):
        g=Gate(self.root/name,lambda:self.clock,s,c)
        g.create()
        return g
    def files(self,g):return list(g.local.glob('local-*'))
    def test_crash_boundaries(self):
        for step in POINTS:
            with self.subTest(step=step):
                self.clock=point(D)
                g=self.fresh(step)
                t=g.lease(7200)
                p,_=g.commit(t,EMPTY,feed(D))
                previous=self.files(g)[0]
                process=CTX.Process(target=kill,args=(g.root,t,p,step))
                process.start();process.join(10)
                self.assertEqual(process.exitcode,71)
                self.clock=point(D,18)
                restart=Gate(g.root,lambda:self.clock,BASE)
                self.assertEqual((previous/'journal').read_bytes(),self.old)
                if step=='after_commit':
                    with self.assertRaises(ValueError):restart.read(p)
                    # Independent expected receipt from the clean reference execution.
                    expected,_=self.g.commit(self.t,self.pin,self.req)
                    self.assertEqual(restart.read(expected),self.g.read(expected))
                else:
                    self.assertEqual(restart.read(p),self.old)
                    new,_=restart.commit(t,p,self.req)
                    self.assertEqual(inspect(restart.read(new))[0],5)
    def test_fsync(self):
        real=os.fsync
        for target in (p for p in POINTS if p.endswith('.before_sync')):
            hits=[]
            def io(fd):
                if hits:raise OSError('sync fault')
                real(fd)
            self.g.inject=lambda step:hits.append(step) if step==target else None
            with patch('gate.os.fsync',io),self.assertRaisesRegex(OSError,'sync fault'):
                self.g.commit(self.t,self.pin,self.req)
            self.assertEqual(hits,[target])
            self.assertEqual(self.g.read(self.pin),self.old)
    def test_db_abort(self):
        with sqlite3.connect(self.g.db) as db:
            db.execute("CREATE TRIGGER refuse BEFORE UPDATE OF head ON control BEGIN SELECT RAISE(ABORT,'denied'); END")
        with self.assertRaisesRegex(sqlite3.IntegrityError,'denied'):
            self.g.commit(self.t,self.pin,self.req)
        self.assertEqual(self.g.read(self.pin),self.old)
    def test_pin_rollback(self):
        backup=self.root/'original'
        backup.write_bytes(self.g.db.read_bytes())
        latest,_=self.g.commit(self.t,self.pin,self.req)
        self.g.db.write_bytes(backup.read_bytes())
        with self.assertRaisesRegex(ValueError,'untrusted'):self.g.read(latest)
        with self.assertRaisesRegex(ValueError,'untrusted'):self.g.recover(latest,self.root/'bad')
    def test_missing_db(self):
        self.g.db.rename(self.root/'hidden.db')
        with self.assertRaises(sqlite3.OperationalError):self.g.read(self.pin)
        self.assertFalse(self.g.db.exists())
    def test_independent(self):
        p=self.files(self.g)[0]
        a=json.loads((p/'manifest').read_bytes())
        for f,h in [('journal',a['sha256']),('manifest',self.pin)]:
            self.assertEqual(subprocess.check_output(['sha256sum',p/f]).decode().split()[0],h)
        self.assertEqual((a['size'],a['rows'],a['previous']),(len(self.old),3,EMPTY))
    def test_race(self):
        ready,go,out=CTX.Queue(),CTX.Event(),CTX.Queue()
        children=[CTX.Process(target=racing,args=(self.g.root,self.t,self.pin,ready,go,out)) for _ in range(2)]
        for child in children:child.start()
        for _ in children:ready.get(timeout=10)
        go.set()
        for child in children:child.join(10);self.assertEqual(child.exitcode,0)
        pair=[out.get(timeout=3) for _ in children]
        pair.remove('stale or missing pin')
        self.assertEqual(inspect(self.g.read(pair[0]))[0],5)
    def test_takeover(self):
        ready,go,out=CTX.Queue(),CTX.Event(),CTX.Queue()
        child=CTX.Process(target=racing,args=(self.g.root,self.t,self.pin,ready,go,out))
        child.start();ready.get(timeout=10)
        self.clock=point(D,19)
        successor=self.g.lease(600)
        go.set();child.join(10)
        self.assertEqual(out.get(timeout=3),'stale fence')
        self.assertEqual(successor[0],2)
        self.g.commit(successor,self.pin,self.req)
    def test_expire(self):
        def tick(step):
            if step=='before_commit':self.clock=point(D,19)
        self.g.inject=tick
        with self.assertRaisesRegex(ValueError,'expired'):self.g.commit(self.t,self.pin,self.req)
        self.assertEqual(self.g.read(self.pin),self.old)
    def test_invalid(self):
        for t in [(1,'fake'),(2,self.t[1])]:
            with self.assertRaises(ValueError):self.g.commit(t,self.pin,self.req)
        with self.assertRaises(ValueError):self.g.lease(90)
        with self.assertRaises(ValueError):self.g.commit(self.t,self.pin,('append',D,'x','y'))
    def test_retry(self):
        p,_=self.g.commit(self.t,self.pin,self.req)
        self.assertEqual(self.g.commit(self.t,p,self.req),(p,'duplicate'))
        with self.assertRaises(ValueError):self.g.read(self.pin)
        with self.assertRaises(ValueError):self.g.read(None)
    def test_missing(self):
        (self.files(self.g)[0]/'manifest').unlink()
        with self.assertRaises(FileNotFoundError):self.g.read(self.pin)
        f=self.root/'recovered'
        self.g.recover(self.pin,f)
        self.assertEqual(f.read_bytes(),self.old)
        with self.assertRaises(FileExistsError):self.g.recover(self.pin,f)
    def test_corruption(self):
        with sqlite3.connect(self.g.db) as db:db.execute("UPDATE history SET backup=?",(b'{}',))
        with self.assertRaises(ValueError):self.g.recover(self.pin,self.root/'copy')
    def test_no_latest(self):
        with sqlite3.connect(self.g.db) as db:db.execute('DELETE FROM history')
        with self.assertRaises(ValueError):self.g.read(self.pin)
    def test_unapproved_suffix(self):
        path=self.files(self.g)[0]/'journal'
        path.chmod(0o600)
        with path.open('ab') as f:f.write(b'{}')
        with self.assertRaises(ValueError):self.g.read(self.pin)
        self.g.recover(self.pin,self.root/'verified')
        self.assertEqual(path.read_bytes(),self.old+b'{}')

class Timing(unittest.TestCase):
    d=date(2008,10,30)
    f=date(2008,10,31)
    m=date(2008,11,3)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clock=stamp(D,0)
        self.s=dict(BASE);self.s[self.d]=13
        self.g=Gate(Path(self.tmp.name)/'store',lambda:self.clock,self.s,{self.f:stamp(self.d,19)})
        self.g.create()
        self.t=self.g.lease(500*86400)
        self.pin=EMPTY
    def call(self,now,q):
        self.clock=now
        self.pin,status=self.g.commit(self.t,self.pin,q)
        return status
    def act(self,k='issue',v='v1',m='P1',minute=None):
        return self.call(stamp(self.d,20,(k=='issue') if minute is None else minute),(k,self.d,m,v))
    def rows(self):return [json.loads(x) for x in self.g.read(self.pin).splitlines()]
    def test_boundary(self):
        self.assertEqual(self.call(stamp(self.d,12),feed(self.d)),'ineligible')
        self.assertEqual(self.call(stamp(self.d,13),feed(self.d)),'valid')
        self.assertEqual(self.rows()[-1]['observed'],'2008-10-30T17:00:00Z')
        self.assertEqual(self.act('prepare'),'prepared')
        self.assertEqual(self.act('prepare',m='B10'),'prepared')
        self.assertEqual(self.act(),'abstain')
        self.assertEqual(self.act(m='B10'),'abstain')
        self.assertEqual(self.rows()[-1]['first_fill'],str(self.m))
        self.assertEqual(self.call(stamp(self.f,16),feed(self.f)),'ineligible')
        self.call(stamp(self.m,16),feed(self.m))
        self.assertEqual(self.rows()[-1]['observed'],'2008-11-03T21:00:00Z')
    def test_later_notice(self):
        self.g.closures[self.f]=stamp(self.d,21)
        with self.assertRaisesRegex(ValueError,'incomplete'):self.act('prepare')
        self.assertEqual(self.call(stamp(self.d,21),('issue',self.d,'P1','v1')),'unavailable')
    def test_changed(self):
        self.act('prepare')
        self.g.closures[self.m]=stamp(self.d,20,1)
        self.assertEqual(self.act(),'unavailable')
    def test_no_successor(self):
        self.clock=stamp(DAYS[-1],17);self.t=self.g.lease(14400)
        self.assertEqual(self.call(stamp(DAYS[-1],20),('prepare',DAYS[-1],'P1','v1')),'unavailable')
    def test_late(self):
        self.assertEqual(self.act('prepare',minute=1),'unavailable')
        self.assertEqual(self.act(),'duplicate')
        self.assertEqual(self.call(stamp(self.d,21),feed(self.d)),'late')
        self.assertFalse(any(q['kind']=='signal' for q in self.rows()))
    def test_skipped(self):
        self.assertEqual(self.act(),'unavailable')
    def test_publish_late(self):
        self.act('prepare')
        old=self.pin
        def slip(hit):
            if hit=='before_commit':self.clock=stamp(self.d,20,2)
        self.g.inject=slip
        with self.assertRaisesRegex(ValueError,'deadline'):self.act()
        self.assertEqual(self.pin,old)
        self.assertEqual(self.act(minute=2),'unavailable')
    def test_stale_partial(self):
        for i,body in enumerate((b'',b'{}',feed(D)[-1])):
            self.assertEqual(self.call(stamp(self.d,14+i),('receive',self.d,'a',body)),('missing','invalid','stale')[i])
        self.act('prepare')
        self.assertEqual(self.act(),'abstain')
    def test_duplicate_fields(self):
        ambiguous=b'{"spx":88,'+feed(self.d)[-1][1:]
        self.assertEqual(self.call(stamp(self.d,14),('receive',self.d,'a',ambiguous)),'invalid')
        self.assertFalse(any(q['kind']=='receipt' for q in self.rows()))
    def test_conflict(self):
        self.call(stamp(self.d,13),feed(self.d))
        self.assertEqual(self.call(stamp(self.d,14),feed(self.d,99)),'conflict')
        self.assertEqual(self.act('prepare'),'unavailable')
    def test_history(self):
        days=[d for d in DAYS if d<self.d and d.weekday()==4][-38:]
        for d in days:self.call(stamp(d,17),feed(d))
        self.call(stamp(self.d,14),feed(self.d,80))
        for v in ('v1','v2'):self.act('prepare',v)
        for v in ('v1','v2'):self.assertEqual(self.act(v=v),'pending')
        self.assertEqual(self.act(),'duplicate')
        prior=self.g.read(self.pin)
        self.call(stamp(self.d,21),feed(self.d,110,'correction'))
        self.assertTrue(self.g.read(self.pin).startswith(prior))
        a,b=[r for r in self.rows() if r['kind']=='signal']
        self.assertEqual((a['target'],b['target'],a['horizon'],a['probability']),(40,40,63,None))
        self.assertNotEqual(a['id'],b['id'])
        self.assertAlmostEqual(float(a['mean']),3880/39)
    def test_cutoff_change(self):
        self.act('prepare')
        self.call(stamp(self.d,20),feed(self.d))
        self.assertEqual(self.act(),'unavailable')
        self.assertEqual(self.rows()[-1]['reason'],'cutoff snapshot changed')
    def test_month(self):
        ends=[d for d,n in zip(DAYS,DAYS[1:]) if d<self.d and d.month!=n.month]
        for d in ends:self.call(stamp(d,17),feed(d))
        self.call(stamp(self.d,14),feed(self.d,90))
        self.act('prepare',m='B10')
        self.assertEqual(self.act(m='B10'),'pending')
        a=self.rows()[-1]
        self.assertEqual((a['target'],float(a['mean']),a['utc']),(0,99.,'2008-10-31T00:01:00Z'))
    def test_interrupted_issue(self):
        self.act('prepare')
        old=self.pin
        def stop():
            def hit(point):
                if point=='head':os._exit(71)
            self.g.inject=hit
            self.act()
        job=CTX.Process(target=stop)
        job.start();job.join(10)
        self.assertEqual(job.exitcode,71)
        self.g=Gate(self.g.root,lambda:self.clock,self.s,self.g.closures)
        self.assertEqual(self.pin,old)
        self.assertEqual(self.act(minute=2),'unavailable')
        self.assertEqual([r['kind'] for r in self.rows()],['header','prepare','miss'])
    def test_scheduled_holiday(self):
        del self.s[self.f]
        self.g=Gate(Path(self.tmp.name)/'holiday',lambda:self.clock,self.s)
        self.g.create()
        self.t=self.g.lease(500*86400)
        with self.assertRaisesRegex(ValueError,'too early'):self.call(stamp(self.d,19),('prepare',self.d,'P1','v1'))
        self.assertEqual(self.act('prepare'),'prepared')
        self.assertEqual(self.act(),'abstain')
        self.assertEqual(self.rows()[-1]['first_fill'],str(self.m))
