import unittest
from pacing import *
class Test(unittest.TestCase):
    def test_match(self):
        self.assertEqual(pay(350000,5),(17500,3500,14000,0,0))
        self.assertEqual(pay(350000,4)[2],12250)
    def test_round(self):
        self.assertEqual(pay(350005,10)[0],35001)
    def test_clip(self):
        self.assertEqual(pay(350000,15,CAP-10000,CAP-10000)[:4],(10000,3500,10000,4000))
    def test_full(self):
        self.assertEqual(pay(350000,40,CAP,CAP)[:4],(0,3500,0,14000))
    def test_calendar(self):
        for k,d in [(26,'2026-12-24'),(27,'2026-12-31')]:
            p=schedule(2026,'2026-01-09' if k==26 else '2026-01-02')
            self.assertEqual((len(p),p[-1][1]),(k,d))
    def test_deadline(self):
        f,r,m=clock('2026-04-05',2)
        self.assertEqual((f,r,m),(date(2026,3,6),date(2026,4,3),date(2026,2,28)))
    def test_reach(self):
        self.assertEqual(reachable([{1:0,2:3},{1:0,2:5}],7)[0],{0,3,5})
    def test_reject(self):
        for k in [dict(base=4),dict(eligible=None),dict(delay=3)]:
            with self.assertRaises(ValueError):simulate('test','BP1',**k)
    def test_additions(self):
        with self.assertRaises(ValueError):pay(350000,10,0,ADD)
    def test_equal(self):
        for k in ['BP1','steady']:
            s,t=simulate('test',k,extra=700)
            self.assertEqual(s['employee'],'9800.00')
            self.assertEqual(s['match'],'3640.00')
    def test_lock(self):
        a,t=simulate('test','BP1',pair=True,extra=700)
        self.assertTrue(all(x['elected_pct']==y['elected_pct'] for x,y in zip(t[::2],t[1::2])))
    def test_prefix(self):
        a,t=simulate('t','BP1',flags=(2,))
        b,u=simulate('t','BP1',flags=(2,9))
        self.assertEqual(t[:12],u[:12])
    def test_salary(self):
        a,t=simulate('t','BP1',raise_pay=True,extra=0)
        self.assertEqual([r['match'] for r in t[12:14]],['140.00','154.00'])
    def test_failures(self):
        for k,d in [('cash',dict(cash=1)),('grid',dict(extra=11)),('capacity',dict(extra=20000))]:
            self.assertEqual(simulate('t','BP1',**d)[0]['status'],k)
