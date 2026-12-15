import unittest,tempfile,subprocess,sys,shutil
from unittest.mock import patch
from reliability import *
from demo import DAYS,data,run,support

class Recovery(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r=Path(t.name)
        self.f=self.r/'source'
        self.s=self.r/'outside'
        self.s.mkdir()
        j=Journal(self.f,DAYS)
        j.receive(DAYS[0],stamp(DAYS[0]),data(0))
        j.close()
        self.old=checkpoint(self.f,self.s,None)
        j=Journal(self.f,DAYS)
        j.receive(DAYS[1],stamp(DAYS[1]),data(1))
        j.close()
        self.pin=checkpoint(self.f,self.s,self.old)
        self.good=self.f.read_bytes()
        self.lines=self.good.splitlines(True)
    def bad(self,x):
        self.f.write_bytes(x)
        with self.assertRaises(ValueError):audit(self.f,self.s,self.pin)
        dest=self.r/'clean'
        receipt=recover(self.f,self.s,self.pin,dest)
        self.assertEqual(receipt['rows'],3)
        self.assertEqual(x,self.f.read_bytes())
        self.assertEqual(self.good,dest.read_bytes())
        with self.assertRaises(FileExistsError):recover(self.f,self.s,self.pin,dest)
    def test_edit(self):self.bad(self.good.replace(b'fixture',b'changed'))
    def test_delete(self):self.bad(self.lines[0]+self.lines[2])
    def test_reorder(self):self.bad(b''.join(self.lines[::-1]))
    def test_replace(self):self.bad(b'other file\n')
    def test_rollback(self):self.bad(b''.join(self.lines[:2]))
    def test_torn(self):self.bad(self.good[:-7])
    def test_partial_append(self):self.bad(self.good+b'{"id":')
    def test_garbage(self):self.bad(self.good+b'garbage\n')
    def test_rehashed(self):
        alt=self.r/'alt'
        j=Journal(alt,DAYS)
        for d in DAYS[:2]:j.receive(d,stamp(d),[1,2,3])
        j.close()
        inspect(alt.read_bytes())
        self.bad(alt.read_bytes())
    def test_pin(self):
        for pin in (None,self.old,'bad'):
            with self.assertRaises(ValueError):audit(self.f,self.s,pin)
    def test_inconsistent(self):
        shutil.copy(self.s/'2.seal',self.s/'1.seal')
        with self.assertRaises(ValueError):recover(self.f,self.s,self.pin,self.r/'new')
    def test_missing_seal(self):
        (self.s/'2.seal').unlink()
        with self.assertRaises(ValueError):validate(self.s,self.pin)
    def test_storage_error(self):
        with patch('reliability.os.fsync',side_effect=OSError('simulated I/O')):
            with self.assertRaises(OSError):recover(self.f,self.s,self.pin,self.r/'new')
        self.assertEqual(self.good,self.f.read_bytes())
    def test_checkpoint_failure(self):
        j=Journal(self.f,DAYS)
        j.receive(DAYS[2],stamp(DAYS[2]),data(2))
        j.close()
        with patch('reliability.os.fsync',side_effect=OSError('simulated full disk')):
            with self.assertRaises(OSError):checkpoint(self.f,self.s,self.pin)
        with self.assertRaises(ValueError):validate(self.s,self.pin)
    def test_kill(self):
        proc=subprocess.Popen([sys.executable,'-c',"""import fcntl,sys,time
with open(sys.argv[1],'ab') as f:
 fcntl.flock(f,fcntl.LOCK_EX)
 f.write(b'{');f.flush()
 print('ready',flush=True)
 time.sleep(60)""",str(self.f)],stdout=subprocess.PIPE)
        try:
            self.assertEqual(proc.stdout.readline(),b'ready\n')
            with self.assertRaises(BlockingIOError):Journal(self.f,DAYS)
        finally:
            proc.kill();proc.wait();proc.stdout.close()
        self.assertEqual(self.f.read_bytes(),self.good+b'{')
        self.bad(self.good+b'{')
    def test_uncommitted(self):
        j=Journal(self.f,DAYS);j.receive(DAYS[2],stamp(DAYS[2]),data(2));j.close()
        self.bad(self.f.read_bytes())
    def test_independent(self):
        self.assertEqual(checkpoint(self.f,self.s,self.pin),self.pin)
        item=json.loads((self.s/'2.seal').read_bytes())
        self.assertEqual(item['rows'],len(self.lines))
        for p,h in [(self.f,item['sha256']),(self.s/'2.seal',self.pin)]:
            self.assertEqual(subprocess.check_output(['sha256sum',p]).decode().split()[0],h)

class Jobs(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)/'job'
        self.j=Journal(self.p,DAYS)
        self.addCleanup(self.j.close)
        self.d=DAYS[223]
        self.b=raw(dict(date=str(self.d),spx=80,bill=2,equity=3))
    def feed(self):
        for i,d in enumerate(DAYS[:223]):self.j.receive(d,stamp(d),data(i))
    def send(self,b,hr=17,r='initial',err=None):
        return ingest(self.j,self.d,stamp(self.d,hr),b,r,err)
    def test_provider(self):
        for i,(b,expected) in enumerate([(b'','missing'),(b'{','invalid'),(b'{}','invalid'),(self.b.replace(b'2008',b'2007'),'stale')]):
            self.assertEqual(self.send(b,16+i),expected)
        self.assertEqual(self.send(b'',20,err='timeout'),'provider-error')
        self.assertEqual(issue(self.j,223,'P1',stamp(self.d,20,1)),'abstain')
        self.assertEqual(self.send(self.b,21),'late')
        self.assertEqual(len(self.j.rows('signal')),1)
    def test_retry(self):
        self.send(self.b)
        self.send(self.b)
        self.assertEqual(self.send(self.b,18),'duplicate')
        self.assertEqual(self.send(self.b.replace(b'80',b'99'),19),'conflict')
        self.assertEqual(len(self.j.rows('receipt')),1)
    def test_conflict_freeze(self):
        self.feed();self.send(self.b);self.send(self.b.replace(b'80',b'99'),18)
        self.assertEqual(issue(self.j,223,'P1',stamp(self.d,20,1)),'unavailable')
    def test_restart(self):
        with patch.object(self.j,'receive',side_effect=OSError('interruption')):
            with self.assertRaises(OSError):self.send(self.b)
        self.j.close()
        j=Journal(self.p,DAYS)
        self.addCleanup(j.close)
        ingest(j,self.d,stamp(self.d,17),self.b)
        self.assertEqual(len(j.rows('receipt')),1)
        self.assertEqual(len(j.rows('attempt')),1)
    def test_revision(self):
        self.feed();self.send(self.b)
        for v in ['v1','v2']:
            self.assertEqual(issue(self.j,223,'P1',stamp(self.d,20,1),v),'pending')
        prefix=self.p.read_bytes()
        self.send(self.b.replace(b'80',b'99'),21,'new')
        self.assertTrue(self.p.read_bytes().startswith(prefix))
        self.assertEqual(issue(self.j,223,'P1',stamp(self.d,22)),'duplicate')
        self.assertEqual(self.j.rows('receipt')[-1]['revises'],str(self.d)+'/initial')
        key=self.j.rows('signal')[0]['id']
        with self.assertRaises(ValueError):verify(self.j,key,DAYS[286])
        self.assertEqual(verify(self.j,key,DAYS[287]),'unavailable')
        self.assertEqual(verify(self.j,key,DAYS[287]),'duplicate')
        self.assertEqual(len(self.j.rows('verification')),1)
        self.assertFalse(support(self.j,'P1','v2','exit')['minimum_met'])
    def test_deadline(self):
        self.assertEqual(issue(self.j,223,'P1',stamp(self.d,21)),'unavailable')
        self.assertEqual(issue(self.j,223,'P1',stamp(self.d,20,1)),'duplicate')
        self.assertFalse(self.j.rows('signal'))
    def test_missing_fill(self):
        self.feed();self.send(self.b)
        issue(self.j,223,'P1',stamp(self.d,20,1))
        with self.assertRaises(ValueError):self.j.paper('P1','v1',DAYS[224])
        self.assertFalse(self.j.rows('paper'))
    def test_successor(self):
        self.assertEqual(issue(self.j,399,'B10',stamp(DAYS[-1],20,1)),'unavailable')
    def test_calendar(self):
        d=date(2008,10,30);f=date(2008,10,31);m=date(2008,11,3)
        s={d:13,f:16,m:16,date(2008,11,1):16}
        c={f:stamp(d,19)}
        self.assertEqual(session(d,stamp(d,12),s,c),'open')
        self.assertEqual(session(d,stamp(d,13),s,c),(False,False))
        self.assertEqual(session(d,stamp(d,20),s,c),(True,True))
        self.assertEqual(session(f,stamp(f),s,c),'closed')
        self.assertEqual(session(m,stamp(m),s,c),'no-successor')
        self.assertEqual(session(d,stamp(d),{d:13,m:16},{}),(True,True))
        self.assertIn('20:00',stamp(f));self.assertIn('21:00',stamp(m))
    def test_inherited(self):
        out=self.p.parent/'replay'
        run(out)
        self.assertEqual((out/'summary.json').read_bytes(),(Path(__file__).parent/'../pv1/summary.json').read_bytes())
        self.assertEqual([inspect((out/f).read_bytes())[0] for f in ['example.jsonl','gap.jsonl']],[527,301])
