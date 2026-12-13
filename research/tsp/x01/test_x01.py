import unittest
from datetime import date,timedelta
from tempfile import TemporaryDirectory
from run import *
from intake import extract

class Checks(unittest.TestCase):
    def setUp(self):
        self.d=[date(1947,1,1)+timedelta(days=i) for i in range(12)]
        self.r=np.zeros((12,2))
        self.r[1,0]=.25
        self.r[2,0]=-.25
        self.r[3,0]=.5

    def test_dividend(self):
        q=extract(['192701,2,0,0,1','201101,92,0,0,1'],6)
        self.assertEqual(list(q),['192701'])
        np.testing.assert_allclose(q['192701'],[.03,.01])

    def test_bad(self):
        for lines in [['193309,-99.99,0,0,1'],['193309,1,0,0,2']*2,['193309,nan,0,0,2']]:
            with self.assertRaises(ValueError): extract(lines,6)

    def test_no_same_close(self):
        with self.assertRaises(ValueError): replay(self.r,'X-B10',0,11,[(1,1,0)])

    def test_drift(self):
        v,w,b=replay(self.r,'X-B10',0,11,[(1,2,0)])
        self.assertAlmostEqual(v[1],1.2)
        self.assertAlmostEqual(w[1],1/1.2)
        self.assertAlmostEqual(v[-1],.95)
        self.assertEqual(w[-1],0)

    def test_fees(self):
        v,_,_=replay(self.r,'X-B10',0,11,[(1,2,0)],10)
        self.assertAlmostEqual(v[-1],.95-.75*.001)

    def test_terminal(self):
        it=np.cumprod(1+self.r,0)
        self.assertAlmostEqual(terminal(it,'X-B10',0,11,[(1,2,0)]),.95)

    def test_lags(self):
        for lag in range(4):
            o=orders('X-F39',self.d,[],{'X-F39':[(1,.4),(2,.4),(9,1.)]},0,11,lag)
            self.assertEqual(o[0][1],2+lag)
            self.assertEqual(len(o),2)
            self.assertEqual(len(replay(self.r,'X-F39',0,11,o)[2]),2 if lag<2 else 1)

    def test_ties(self):
        for n,w in [(10,0),(39,1)]:
            z=decisions([],np.ones(45),list(range(45)),n)
            self.assertEqual(z[0],(n-1,w))

    def test_saturday(self):
        self.assertEqual(calendar(self.d[:6])[1],[4])

    def test_month(self):
        dates=[date(1950,1,30),date(1950,1,31),date(1950,2,1)]
        self.assertEqual(calendar(dates)[0],[1])

    def test_week_gap(self):
        d=[date(1933,3,3),date(1933,3,15)]
        self.assertEqual(calendar(d)[1],[0])

    def test_reset(self):
        d=[date(1999,12,1),date(1999,12,3),date(2000,1,7),date(2000,1,14),date(2000,1,21)]
        q=orders('X-F39',d,[],{'X-F39':[(1,1),(2,1),(3,1)]},0,4)
        self.assertEqual(len(q),2)

    def test_prefix(self):
        d=[self.d[0]+timedelta(days=i) for i in range(800)]
        z=np.linspace(1,2,800)
        e,p=plan(d,z)
        z[450:]=.4
        _,q=plan(d,z)
        for k in TACT:
            self.assertTrue([x for x in p[k] if x[0]<450])
            self.assertEqual([x for x in p[k] if x[0]<450],[x for x in q[k] if x[0]<450])
            self.assertEqual([x for x in p[k] if x[0]<450],decisions(d,z[:450],calendar(d)[int(k=='X-F39')],10 if k=='X-B10' else 39))

    def test_depth(self):
        np.testing.assert_allclose(depth(np.array([1.,2.,1.,1.5,3.])),[0,0,.5,.25,0])

    def test_holm(self):self.assertEqual(holm([.03,.02]),[.04,.04])

    def test_censor(self):
        rows,g=episodes(self.d,[(1,2,0,.8)],np.ones(12),np.ones(12),0,11,[0,5,11])
        self.assertTrue(rows[0]['censored'])
        self.assertIsNone(rows[0]['false_exit'])

    def test_cluster(self):
        eq=np.array([1,.95,.9,.9,.8,.85,.87,.84,.91,.99,1,1.02])
        rows,g=episodes(self.d,[(1,2,0,.8),(3,4,1,1),(5,6,0,1),(7,8,1,1)],eq,eq,0,11,[0,5,11])
        self.assertEqual((len(rows),len(g)),(2,1))

    def test_boot(self):
        with TemporaryDirectory() as tmp:
            m=inference(np.tile([1.,0.,-.2,.2],(20,1)),12,Path(tmp)/'z')
            self.assertEqual(m['holm'],[.0002,1.])
            np.testing.assert_allclose(m['floor'],[-.2,.2])

    def test_flat(self):
        rows,_=episodes(self.d,[(1,2,0,.8),(4,5,1,1)],np.arange(1,13.),np.ones(12),0,11,[0,5,11])
        self.assertEqual(rows[0]['flat_log'],rows[0]['net_log'])
