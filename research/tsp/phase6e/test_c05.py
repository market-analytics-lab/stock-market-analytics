from unittest import TestCase
from decimal import Decimal
from analog import *
from evaluate import support,holm,load,resample
from verify import matrix
from tempfile import TemporaryDirectory
from pathlib import Path

def s(i,c=None):
    t=date(1970,1,1)+timedelta(days=i)
    return dict(t=t,end=t+H,start=t-timedelta(days=90),at=i,cycle=i if c is None else c,paths=())

class Tests(TestCase):
    def test_euclidean(self):
        self.assertEqual(distance([0,0],[3,4],False),5)
    def test_dtw(self):
        self.assertEqual(distance([1,2,2,3],[1,1,2,3],True),0)
    def test_band(self):
        x=[0]*8+[1]*2
        y=[0]+[1]*9
        self.assertGreater(distance(x,y,True),0)
        self.assertEqual(distance(x,y,True),matrix(x,y))
    def test_scale(self):
        a,b=prefix(np.arange(63.))
        c,d=prefix(4*np.arange(63.)+7)
        np.testing.assert_allclose(a,c)
        np.testing.assert_allclose(4*b,d)
    def test_bad(self):
        for x in [[0]*62,[np.nan]*63]:
            with self.assertRaises(ValueError):prefix(x)
        with self.assertRaises(ValueError):load(b'')
        self.assertIsNone(prefix(np.ones(63)))
    def test_ratio(self):
        self.assertIsNone(ratios(1,1,0,1))
        self.assertEqual(ratios(2,6,4,2),[3,.5])
    def test_embargo(self):
        self.assertTrue(eligible(s(182),s(0)))
        self.assertFalse(eligible(s(181),s(0)))
    def test_self(self):
        for a in (s(300),s(1,300),s(400)):
            self.assertFalse(eligible(s(300),a))
    def test_ties(self):
        a=pick([(1,s(i)) for i in range(700,-1,-100)])
        self.assertEqual([q['at'] for _,q in a],[0,100,200,300,400])
    def test_overlap(self):
        self.assertEqual(len(pick([(1,s(0)),(2,s(90)),(3,s(100,0)),(4,dict(s(101),at=62))])),1)
    def test_label(self):
        q=dict(s(0),id=0)
        events=[{},dict(confirmed=q['end'])]
        self.assertEqual(label(q,events,q['end']),1)
        self.assertIsNone(label(q,events,q['t']))
        self.assertEqual(label(q,[{}],q['end']),0)
    def test_train(self):
        self.assertEqual(len(train_at([dict(s(i),y=1) for i in (0,1,2)],s(92)['t'])),1)
    def test_connected(self):
        self.assertEqual(clusters([s(1),s(50),s(130),s(250),s(400,250)]),[[0,1,2],[3,4]])
    def test_gates(self):
        self.assertFalse(support(range(19),[0,1]*25))
        self.assertFalse(support(range(20),[0,1]*19))
        self.assertTrue(support(range(20),[0,1]*20))
    def test_holm(self):
        np.testing.assert_allclose(holm([.03,.01,1]),[.06,.03,1])
        self.assertEqual(len(PAIRS),14)
    def test_future(self):
        days=[date(1960,1,1)+timedelta(days=i) for i in range(1100)]
        p=[Decimal(100+i%40) for i in range(1100)]
        def pre(d,v):
            rows=features(d,v,detect(d,v))
            return [(q['base'],q['S'],q['paths'][0].tolist()) for q in rows if q['at']<900 and 'base' in q]
        a=pre(days[:900],p[:900])
        self.assertTrue(a)
        self.assertEqual(a,pre(days,p[:900]+[Decimal(1)]*200))
    def test_draws(self):
        with TemporaryDirectory() as d:
            def rep():return resample(np.arange(48.).reshape(24,2),[[i] for i in range(24)],2,Path(d))
            self.assertEqual(rep(),rep())
    def test_neighbor_tail(self):
        def q(i):
            return dict(s(i),paths=prefix(np.cos(np.arange(63.)+i)))
        a=matches(q(1000),[q(i) for i in range(0,900,100)])
        b=matches(q(1000),[q(i) for i in range(0,1300,100)])
        for k in PATHS:
            self.assertEqual([r['at'] for _,r in a[k]],[r['at'] for _,r in b[k]])
            self.assertEqual(len(a[k]),5)
