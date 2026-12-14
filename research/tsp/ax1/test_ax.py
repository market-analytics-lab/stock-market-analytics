import unittest,tempfile
from datetime import timedelta
from pathlib import Path
from clocks import *
from engine import orders,replay
class Checks(unittest.TestCase):
    def test_fixed(self):
        a=np.ones((65,2));a[0]=99,98;a[2]=.90,1;a[-1]=1.1,1.04
        r=forward(a,1)
        self.assertAlmostEqual(r['excess'],.06)
        self.assertEqual(r['underwater'],1)
        self.assertTrue(r['deep'])
    def test_relative(self):
        a=np.ones((64,2));a[4,0]=2;a[-1,1]=1.02
        z=forward(a,0)
        self.assertEqual(z['loss'],0)
        self.assertEqual(z['max_dd'],.5)
        self.assertAlmostEqual(z['excess'],-.02)
    def test_tail(self):
        self.assertFalse(forward(np.ones((63,2)),0))
    def test_week(self):
        self.assertEqual(review([3,7,12],3,8),(7,'eligible'))
        self.assertEqual(review([3,7,12],3,7),(None,'restored'))
        self.assertEqual(review([3,7],7,None),(None,'tail'))
    def test_current_signal(self):
        self.assertEqual(review([3,7],4,8)[0],7)
    def test_information(self):
        a=np.arange(1.,401)
        a[290]=200
        def f(x):return predictors(x,list(range(0,400,20)),list(range(0,400,5)),285,300)
        self.assertAlmostEqual(f(a)['rebound'],np.log(301/200))
        self.assertEqual(f(a),f(a[:301]))
        self.assertEqual(f(a),f(np.r_[a[:301],np.zeros(99)]))
    def test_warmup(self):
        with self.assertRaises(ValueError):predictors(np.arange(9),[],[],1,3)
    def test_merge(self):
        r=[dict(i=0,a=6),dict(i=69),dict(i=130),dict(i=194)]
        self.assertEqual(merge(r),2)
        self.assertEqual([q['group'] for q in r],[1,1,1,2])
    def test_gates(self):
        self.assertFalse(supported(19,40));self.assertTrue(supported(20,20))
    def test_train(self):
        t=[dict(review_end=date(1970,1,1)),dict(review_end=date(1969,12,31)),{}]
        self.assertEqual(training(t,1970),t[1:2])
    def test_synthetic_fit(self):
        rng=np.random.default_rng(101)
        a=[dict(zip(BASE+['rebound'],rng.normal(size=6)),review=date(1965,1,1),
                review_end=date(1965,5,1),beat=i%2) for i in range(44)]
        for i in range(2):
            a[i+42].update(review=date(1968,1,1),review_end=date(1968,4,1))
        fit(a);pred=a[-2]['AX1']
        a[-1]['drawdown']=100;fit(a)
        self.assertEqual(pred,a[-2]['AX1'])
        self.assertTrue(0<pred<1)
    def test_paired_inference(self):
        a=[dict(beat=i%2,group=i//2,B0=.5,B1=.5,AX1=.47+.06*((i//3)%2)) for i in range(48)]
        with tempfile.TemporaryDirectory() as t:
            self.assertFalse(estimate(a[:38],Path(t))['passed'])
            self.assertEqual(estimate(a,Path(t)),estimate(a,Path(t)))
    def test_chronology(self):
        d=[date(1970,1,1)+timedelta(days=i) for i in range(8)]
        sig={'X-F39':[(1,.4),(4,1.)]}
        for lag in range(4):
            self.assertEqual(orders('X-F39',d,[],sig,0,7,lag)[0][1],2+lag)
    def test_account(self):
        t=np.zeros((5,2));t[2,0]=.1
        v,w,b=replay(t,'X-F39',0,4,[(1,2,.4),(3,4,1.)])
        self.assertAlmostEqual(v[-1],1.08)
        self.assertEqual(w[2],.4)
