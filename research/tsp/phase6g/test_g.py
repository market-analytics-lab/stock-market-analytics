import unittest
from datetime import timedelta
from candles import geometry,sequence,clip_check,D
from forecast import *

G=tuple(map(D,'10 13 9 12'.split()))
R=(G[3],G[1],G[2],G[0])
class Tests(unittest.TestCase):
    def test_geometry(self):self.assertEqual(geometry(G),(2,1,1,4))
    def test_bad(self):
        for b in [(D(0),*G[1:]),(G[0],G[0],*G[2:]),(D('NaN'),*G[1:])]:
            with self.assertRaises(ValueError):geometry(b)
    def test_flat(self):
        for a in ('0','.01','.011'):
            self.assertIsNone(sequence([(D(1),1+D(a),D(1),D(1))]+[G]*6+[R,G]))
    def test_short(self):self.assertIsNone(sequence([G,R,G]))
    def test_pattern(self):
        self.assertEqual(sequence([G]*7+[R,G]),1)
        self.assertEqual(sequence([G]*7+[R,R]),0)
        self.assertEqual(sequence([G]*7+[R,(*G[:3],G[0])]),0)
    def test_source(self):
        self.assertIn('up(i)&&down(i-1)&&up(i-2)',(REPO/'generate_spx_candle_report.cjs').read_text())
    def test_receipts(self):
        with self.assertRaises(ValueError):load(b'2011')
        with self.assertRaises(ValueError):clip_check(b'2011')
    def test_interaction(self):
        for i in (0,1):
            for j in (0,1):
                self.assertEqual(inputs(i,1,j)['ps'],int(i and j))
        self.assertNotIn('shape',inputs(0,1))
    def test_change(self):
        d=[date(1980,1,1)+timedelta(i) for i in range(4)]
        e=detect(d,list(map(D,[100,90,94,98])))
        self.assertEqual([(q['direction'],q['at']) for q in e],[('high',1),('low',3)])
    def test_prefix(self):
        d=[date(1978,1,1)+timedelta(i) for i in range(1100)]
        p=[D(str(100+12*np.sin(i*.04))) for i in range(len(d))]
        a=features(d[:850],p[:850])
        self.assertTrue(a)
        for tail in [p[850:],[D(500)]*250]:
            self.assertEqual(a,features(d,p[:850]+tail)[:len(a)])
        self.assertTrue(all(q['confirmed']<=q['day'] for q in a))
    def test_maturity(self):
        r=[dict(i=i) for i in range(4)]
        d=[date(1999,12,29)+timedelta(i) for i in range(4)]
        label(r,d,[1,2,3,1])
        self.assertEqual([q['y'] for q in r],[0,None,None,None])
        self.assertFalse(training(r,2000))
        self.assertEqual(training(r,2001),r[:1])
    def test_support(self):
        s=[dict(cycle=i,y=j,phase=j,lag=k) for i in range(19) for j in range(2) for k in range(2)]
        self.assertEqual(counts(s*2),[19]*8)
    def test_walk_gate(self):
        self.assertFalse(any(q['issued'] for q in walk([])))
    def test_all_models(self):
        rng=np.random.default_rng(71)
        t=[dict(zip(BASE,rng.normal(size=5)),**inputs(i%2,i//2%2,i//4%2),y=i//8%2) for i in range(256)]
        s=[q.copy() for q in t[:2]]
        fit(t,s,EXTRA)
        a=s[0].copy()
        s[1]['depth']=1e5
        fit(t,s,EXTRA)
        self.assertEqual(a,s[0])
        for k in EXTRA:self.assertTrue(0<a[k]<1)
    def test_no_calls(self):
        self.assertIsNone(calls(np.array([1,0]),np.zeros(2))['precision'])
    def test_family(self):
        self.assertEqual(len(TESTS),12)
        self.assertAlmostEqual(holm([.001]+[1]*11)[0],.012)
