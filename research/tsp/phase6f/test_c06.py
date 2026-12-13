import unittest,tempfile
from datetime import timedelta
from scipy.stats import norm
from study import *
from scales import haar,slope,change,forward,fit,signed,SCALES


def tape():
    d=[date(1957,3,1)+timedelta(days=i) for i in range(1150)]
    d=[t for t in d if t.weekday()<5]
    u=np.random.default_rng(345).normal(0,.01,len(d))
    return d,np.exp(u.cumsum()),{i for i in range(len(d)-1) if d[i].month!=d[i+1].month}


class Test06(unittest.TestCase):
    def test_haar(self):
        for n in SCALES:
            self.assertEqual(haar(np.arange(n),n),n**3/16)
            self.assertEqual(haar(np.ones(n),n),0)
        self.assertEqual(haar([100,1,1,2,2],4),1)

    def test_bad_scales(self):
        for x,n in [([2],4),([1]*8,8),([1,2,3,np.nan],4)]:
            with self.assertRaises(ValueError):haar(x,n)
        for x in [np.ones(252),np.arange(251)]:
            with self.assertRaises(ValueError):slope(x)

    def test_ols(self):
        self.assertAlmostEqual(slope(np.arange(252)),2)
        x=np.sin(np.arange(252)*.36)
        y=[np.log(np.mean(np.square(x[k:]-x[:-k]))/2) for k in SCALES]
        self.assertAlmostEqual(slope(x),np.polyfit(np.log(SCALES),y,1)[0])

    def test_alarm_reset(self):
        r=np.r_[np.ones(252),5.,3.,1.,1.]
        np.testing.assert_array_equal(np.where(change(r))[0],[253])

    def test_filter(self):
        a,b,v=forward(np.array([.4]),[.5,2],.8)
        p=.77*norm.pdf(.4,scale=2)
        q=.23*norm.pdf(.4,scale=.5)
        self.assertAlmostEqual(b,p/(p+q))
        self.assertAlmostEqual(np.exp(a),p+q)
        self.assertEqual(v[-1],b)

    def test_no_smoothing(self):
        r=np.linspace(-2,2,100)
        v=forward(r,[.5,2])[2]
        for i in range(1,101):
            self.assertEqual(forward(r[:i],[.5,2])[1],v[i-1])

    def test_unfit(self):
        with self.assertRaises(ValueError):fit(np.ones(251))
        with self.assertRaises(ValueError):forward(np.array([.5]),[2,1])

    def test_prefix(self):
        d,p,m=tape()
        def built(d,p):
            h,f=states(d,np.diff(np.log(p)))
            self.assertTrue(all(a['low']<a['high'] and a['through'].year<a['year'] for a in f))
            return features(d,p,h,m)[0]
        a=built(d,p)
        self.assertLess(a[-1]['day'],d[-1])
        k=a[7]['ix']+1
        b=built(d[:k],p[:k])
        c=built(d,np.r_[p[:k],p[k:]*2])
        self.assertEqual(a[:8],b)
        self.assertEqual(b,c[:8])

    def test_weekly(self):
        d,p,m=tape()
        a=features(d,p,np.ones(len(d)),m)[0]
        for q in a:
            weeks={}
            for i in range(q['ix']):
                if d[i].isocalendar()[:2]!=q['day'].isocalendar()[:2]:
                    weeks[d[i].isocalendar()[:2]]=p[i]
            w=list(weeks.values())[-39:]
            self.assertEqual(q['weekly'],int(w[-1]>np.mean(w)))
            self.assertAlmostEqual(q['ret4'],np.log(p[q['ix']]/p[q['ix']-4]))

    def test_censor(self):
        q=[dict(day=date(1979,9+i,1),ix=i) for i in range(4)]
        label(q,[3,1,5,3])
        self.assertEqual([a['loss'] for a in q],[0,None,None,None])
        self.assertEqual(training(q,1980),q[:1])
        q[0]['end']=date(1980,1,1)
        self.assertFalse(training(q,1980))

    def test_gap(self):
        q=[dict(day=date(1979,i,1),ix=i) for i in [1,2,3,5]]
        with self.assertRaises(AssertionError):label(q,[1]*4)

    def test_gate(self):
        self.assertTrue(gate([0]*216+[1]*24))
        self.assertFalse(gate([0]*217+[1]*23))
        self.assertFalse(gate([0]*200+[1]*39))

    def test_walk(self):
        rng=np.random.default_rng(73)
        rows=[]
        for i in range(264):
            row={c:rng.normal() for c in BASE+sum(ADD.values(),[])}
            row.update(day=date(1959+i//12,i%12+1,1),ix=i)
            rows.append(row)
        label(rows,rng.normal(size=len(rows)))
        self.assertEqual(walk(rows)[0]['n'],249)
        p=rows[-12]['pred'].copy()
        for q in rows[-14:]:
            q['loss']=1
        rows[-1]['h4']=1e6
        walk(rows)
        self.assertEqual(rows[-12]['pred'],p)
        self.assertTrue(all(0<v<1 for v in p.values()))

    def test_units(self):
        g,p=units([1,0,1,1,0,0,1])
        self.assertEqual(p,[[0,1,2,3],[6]])
        self.assertEqual(len(g),4)

    def test_episode_support(self):
        self.assertTrue(allowed([1,0,0]*20))
        self.assertFalse(allowed([1,0]*100))
        self.assertFalse(allowed([1,0,0]*19))

    def test_surrogate(self):
        r=np.arange(1.,12)
        t=signed(r,np.array([1,-1,1]))
        np.testing.assert_array_equal(abs(t),r)
        self.assertEqual(t[4]*t[7],r[4]*r[7])
        x=np.sin(np.arange(300))
        self.assertEqual(surrogate(x,np.array([251])),surrogate(x,np.array([251])))

    def test_inference(self):
        self.assertEqual(len(PAIRS),13)
        np.testing.assert_allclose(holm([.02,.01,.8]),[.04,.03,.8])
        with tempfile.TemporaryDirectory() as t:
            def go():return resample(np.ones((6,2)),[[0,1],[2,3,4],[5]],2,Path(t))
            r=go()
            self.assertEqual(r,go())
            self.assertEqual(r['interval'],[[1,1],[1,1]])

    def test_admission(self):
        with self.assertRaises(ValueError):load(b"2011-01-01,1")
        with self.assertRaises(ValueError):run(b"",Path("."))

    def test_likelihood_gradient(self):
        from scales import objective
        u=np.random.default_rng(12).normal(size=500)
        a=np.array([.7,1.7])
        def f(x):return -forward(u,x)[0]/len(u)
        v,g=objective(a,u)
        self.assertAlmostEqual(v,f(a))
        np.testing.assert_allclose(g,[(f(a+h)-f(a-h))/2e-5 for h in np.eye(2)*1e-5],atol=1e-8)
