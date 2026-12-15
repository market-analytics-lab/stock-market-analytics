import tempfile,unittest
from demo import *
class Test(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=Path(t.name)/'j'
        self.j=Journal(self.path,DAYS)
        self.addCleanup(self.j.close)
    def feed(self,n=224):
        for i,d in enumerate(DAYS[:n]):self.j.receive(d,stamp(d),data(i))
    def test_dst(self):
        self.assertIn('21:00',stamp(DAYS[0]))
        self.assertIn('20:00',stamp(DAYS[140]))
    def test_invalid(self):
        for d,v in [(date(2008,1,5),[1]*3),(DAYS[0],[1]),(DAYS[0],[1,0,2])]:
            with self.assertRaises(ValueError):self.j.receive(d,stamp(d),v)
    def test_duplicates(self):
        self.feed(1)
        with self.assertRaises(ValueError):self.feed(1)
    def test_order(self):
        self.j.receive(DAYS[1],stamp(DAYS[1]),data(1))
        with self.assertRaises(ValueError):self.feed(1)
        with self.assertRaises(ValueError):self.j.receive(DAYS[3],stamp(DAYS[2]),data(3))
    def test_incomplete(self):
        for m in ['P1','B10']:
            with self.assertRaises(ValueError):self.j.issue(1,m)
            with self.assertRaises(ValueError):self.j.issue(399,m)
    def test_missing(self):
        self.j.issue(223,'P1')
        self.assertEqual(self.j.rows('signal')[0]['status'],'abstain')
    def test_version(self):
        self.feed()
        for v in ('v1','v2'):self.j.issue(223,'P1',v)
        a,b=self.j.rows('signal')
        self.assertNotEqual(a['id'],b['id'])
        self.assertEqual(a['target'],40)
        self.assertIsNone(a['probability'])
        with self.assertRaises(ValueError):self.j.issue(223,'P1')
    def test_revision(self):
        self.feed()
        self.j.issue(223,'P1')
        snap=self.path.read_bytes()
        r=self.j.rows('signal')[0]
        self.assertEqual(float(r['mean']),sum(data(i)[0] for i in range(33,224,5))/39)
        self.j.receive(DAYS[223],stamp(DAYS[224]),[500]*3,'fix')
        self.j.receive(DAYS[225],stamp(DAYS[225]),[900]*3)
        self.assertTrue(self.path.read_bytes().startswith(snap))
        self.assertEqual(self.j.rows('signal')[0],r)
        self.assertEqual(self.j.originals()[str(DAYS[223])]['spx'],80)
    def test_ties(self):
        for d in DAYS[:219]:self.j.receive(d,stamp(d),[100]*3)
        self.j.issue(218,'P1')
        self.assertEqual(self.j.rows('signal')[0]['target'],100)
    def test_month(self):
        for d in DAYS[:219]:self.j.receive(d,stamp(d),[100]*3)
        self.j.issue(218,'B10')
        self.assertEqual(self.j.rows('signal')[0]['target'],0)
    def test_maturity(self):
        self.feed()
        self.j.issue(223,'P1')
        k=self.j.rows('signal')[0]['id']
        with self.assertRaises(ValueError):self.j.verify(k,DAYS[286])
        self.j.verify(k,DAYS[287])
        self.assertEqual(self.j.rows('verification')[0]['status'],'unavailable')
    def test_restart(self):
        self.feed(4)
        self.j.close()
        Journal(self.path,DAYS,self.j.tip).close()
        with self.assertRaises(ValueError):Journal(self.path,DAYS,'bad')
    def test_corrupt(self):
        self.feed(4)
        self.j.close()
        s=self.path.read_bytes()
        for v in (s[:-1],s.replace(b'fixture',b'changed')):
            self.path.write_bytes(v)
            with self.assertRaises(ValueError):Journal(self.path,DAYS)
    def test_lock(self):
        with self.assertRaises(BlockingIOError):Journal(self.path,DAYS)
    def test_probability(self):
        r=probability([0,1],[.25,.75],[.5,.5],.5)
        self.assertEqual((r['skill'],r['brier'],r['auc'],r['far']),(.75,.0625,1,0))
    def test_replay(self):
        p=self.path.parent/'run'
        run(p)
        j=Journal(p/'example.jsonl',DAYS)
        self.addCleanup(j.close)
        self.assertFalse(support(j,'P1','v1','review')['minimum_met'])
        for r in j.rows('verification'):
            i=DAYS.index(date.fromisoformat(r['origin'].split('/')[-1]))+1
            self.assertAlmostEqual(r['excess'],data(i+63)[1]/data(i)[1]-data(i+63)[2]/data(i)[2])
        for r in j.rows('paper'):
            w=1 if '/Equity/' in r['id'] else 0 if '/Bills/' in r['id'] else .8
            a,b=w/100,(1-w)/100
            fills=dict(r['fills'])
            for i,d in enumerate(DAYS[:396]):
                u,v=data(i)[1:]
                value=a*u+b*v
                if str(d) in fills:
                    f=fills[str(d)]
                    a,b=value*f/u,value*(1-f)/v
            self.assertAlmostEqual(value,r['wealth'])
        self.assertEqual(j.rows('paper')[3]['fills'][1][0],str(DAYS[224]))
    def test_grouped(self):
        for n in (3,6):
            self.assertIsNone(synthetic_interval([[0,1]]*19,n))
            self.assertEqual(synthetic_interval([[0,1]]*20,n),[.5,.5])
    def test_prefix(self):
        for k in (1,2):
            j=Journal(self.path.parent/str(k),DAYS)
            for i,d in enumerate(DAYS[:224]):j.receive(d,stamp(d),data(i))
            j.issue(223,'P1')
            j.receive(DAYS[224],stamp(DAYS[224]),[k]*3)
            if k==1:first=j.rows('signal')
            else:self.assertEqual(first,j.rows('signal'))
            j.close()
