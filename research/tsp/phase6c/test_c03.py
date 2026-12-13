from datetime import date
import unittest
import numpy as np
from model import (completed,feature,pivot,prepare,forecast,original,START,groups,
                   support,logistic,comparisons)
from run import verify
from stats import ranks,calls,curves,weights,adjust,compare


def fixture(n=815):
    d=[date(1871+i//12,i%12+1,1) for i in range(n)]
    p=100+22*np.sin(np.arange(n)*.22)+np.cos(np.arange(n)*.67)
    return d,p


class TestC03(unittest.TestCase):
    def test_js(self):
        d,p=fixture()
        x,a,y=prepare(p)
        self.assertEqual(verify(d,p,x,a,y,*forecast(x,y,False))['origins'],92)

    def test_partial(self):
        d,p=fixture()
        p[-1]=1e6
        dates,v=completed(d,p,d[-2])
        self.assertEqual(dates,d[:-1])
        self.assertLess(v.max(),130)

    def test_gap(self):
        d,p=fixture()
        with self.assertRaises(ValueError):
            completed(d[:5]+d[6:],np.delete(p,5),d[-1])

    def test_volatility(self):
        p=np.ones(40)
        p[17]=2
        v=feature(p,30)
        self.assertEqual(v[8],0)
        self.assertGreater(v[9],0)

    def test_dominance(self):
        p=np.full(60,110.)
        p[30]=90
        self.assertEqual(pivot(p,30),[False,False,False,True])
        p[30]=130
        self.assertEqual(pivot(p,30),[True,False,False,False])
        p[30]=132
        self.assertEqual(pivot(p,30),[False,False,True,False])

    def test_asymmetry(self):
        p=np.full(50,105.1)
        p[30]=100
        p[38]=117
        self.assertTrue(pivot(p,30)[3])

    def test_maturity(self):
        p=np.full(60,110.)
        p[30]=90
        self.assertIsNone(pivot(p[:42],30))
        self.assertEqual(prepare(p[:43])[2][27,3],1)
        self.assertTrue(np.isnan(prepare(p[:42])[2][27,3]))

    def test_minimum(self):
        with self.assertRaises(ValueError):
            original(np.ones((239,16)),np.zeros((239,4)),np.ones((1,16)))

    def test_prefix(self):
        d,p=fixture()
        x,a,y=prepare(p)
        u=forecast(x,y,True)[0]
        v=forecast(x[:780],prepare(p[:780])[2],True)[0]
        np.testing.assert_allclose(v[START:],u[START:len(v)],atol=1e-12)
        p[769:]*=2
        x,a,y=prepare(p)
        np.testing.assert_allclose(forecast(x,y,True)[0][START:769],u[START:769],atol=1e-12)

    def test_exact_refit(self):
        d,p=fixture()
        x,a,y=prepare(p)
        u=forecast(x,y,True)[0]
        y[START-15]=1-y[START-15]
        changed=forecast(x,y,True)[0]
        np.testing.assert_array_equal(u[START:START+60],changed[START:START+60])
        self.assertFalse(np.allclose(u[START+60],changed[START+60]))

    def test_groups(self):
        self.assertEqual(groups(np.array([1,1,1,0,0,1])).tolist(),[0,0,0,1,2,3])

    def test_calibration_gate(self):
        self.assertFalse(support(np.r_[np.ones(100),np.zeros(150)],True))
        self.assertTrue(support(np.tile([1,1,1,0,0,0,0,0,0,0],24),True))

    def test_calibration(self):
        x=np.array([[-1.],[1.]]*30)
        y=np.tile([0.,1.],30)
        z,w=logistic(x,y,x)
        self.assertAlmostEqual(z.mean(),.5)
        self.assertGreater(w[1],0)

    def test_oof_clock(self):
        d,p=fixture(1100)
        y=np.tile([1.,1.,1.,0.,0.,0.,0.,0.,0.,0.],110)
        u=np.linspace(.01,.3,len(p))
        a=np.zeros((len(p),5))
        a[:,0]=u
        pred,folds=comparisons(p,y,u,a)
        i=START+300
        self.assertTrue(np.isfinite(pred['K'][i]))
        y[i-15:]=1-y[i-15:]
        u[i+1:]=.9
        pred2,_=comparisons(p,y,u,a)
        self.assertAlmostEqual(pred['K'][i],pred2['K'][i])

    def test_threshold(self):
        a=np.arange(130)/130
        self.assertEqual(ranks(a,0)[120],108/130)
        a[120:]=0
        self.assertEqual(ranks(a,0)[120],108/130)

    def test_alerts(self):
        a=np.array([1,1,1,0,0,0])
        hits=calls(np.arange(6),a,a*.6,dict.fromkeys(range(6),.5),np.array([0,0,0,1]))
        self.assertEqual((hits['calls'],hits['group_hits']),(3,1))

    def test_ties(self):
        r,f,p=curves(np.array([0,1,1,0]),np.full(4,.5))
        self.assertAlmostEqual(np.trapezoid(r,f),.5)
        self.assertAlmostEqual(np.diff(r)@p[1:],.5)

    def test_resample(self):
        y=np.tile([1,1,1,0,0],10)
        w=weights(y)
        np.testing.assert_array_equal(w,weights(y))
        np.testing.assert_array_equal(w[:,0],w[:,2])
        self.assertEqual(compare(y,dict(a=y,b=y),'a','b')['status'],'unavailable')

    def test_holm(self):
        tests=[dict(p=v) for v in (.04,.03,1.)]
        adjust(tests)
        self.assertEqual([t['holm'] for t in tests],[.09,.09,1.])
