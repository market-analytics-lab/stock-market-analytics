import unittest
from plan import *
from pacing import simulate
from decimal import Decimal as D
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data={(n,u,a):solve(n,u,a) for n in PANEL for u in ['usd','pct'] for a in ARMS}
    def test_replay(self):
        for n,c in CASES.items():
            for a in ARMS[:2]:
                s,r=simulate(n,a,**c)
                t,w=self.data[n,'pct',a]
                self.assertEqual([x['employee'] for x in r],[x['employee'] for x in w])
                self.assertEqual(s['matched'],t['status']=='ok')
    def test_money(self):
        for (n,u,a),(s,r) in self.data.items():
            used=match=auto=0
            for q in r:
                b=D(q['basic'])
                e=min(24500-used,D(q['election'])*(b/100 if u=='pct' else 1))
                used+=e
                m=min(e,b*3/100)+min(max(D(0),e-b*3/100),b/50)/2
                match+=m;auto+=b/100
                self.assertEqual((e,used,m),tuple(D(q[k]) for k in ('employee','ytd','match')))
                self.assertLessEqual(used,24500)
                if s['status']=='ok':
                    self.assertGreaterEqual(24500-used,sum(D(t['basic'])/20 for t in r[q['check']:]))
                    self.assertGreaterEqual(D(s['reserve'])+sum(D(t['basic'])/10 for t in r[:q['check']]),used)
            self.assertEqual((used,match,auto),tuple(D(s[k]) for k in ('employee','match','automatic')))
            if s['status']=='ok':self.assertEqual((used,match),(D(s['target']),4*auto))
    def test_budget(self):
        for n in PANEL:
            self.assertEqual(len({(s['reserve'],s['target']) for (c,u,a),(s,r) in self.data.items() if c==n}),1)
    def test_grid(self):
        self.assertEqual(2101%35,1)
        self.assertEqual(solve('grid','pct','half')[0]['status'],'grid')
        self.assertEqual(solve('grid','usd','half')[0]['employee'],'11201.00')
    def test_locked(self):
        t=solve('fixed16','pct','half')[0]
        self.assertTrue(t['grid_possible'])
        self.assertEqual(t['target_cash_gap'],'1400.00')
        self.assertEqual(16*1400+10*210,24500)
        self.assertFalse(solve('fixed18','usd','half')[0]['grid_possible'])
    def test_delay(self):
        for n,i in [('multi',7),('delay1',8),('delay2',9)]:
            r=solve(n,'pct','half')[1]
            self.assertEqual(next(x['check'] for x in r if x['flag']),i)
            for x in r:self.assertTrue(str(x['file_slot'])<=str(x['receipt_slot'])<str(x['period']))
    def test_pair(self):
        for u in ['pct','usd']:
            x=[q['election'] for q in solve('paired',u,'half')[1]]
            self.assertEqual(x[1::2],x[::2])
    def test_raise(self):
        self.assertEqual(solve('raise','usd','half')[0]['employee'],'11655.00')
    def test_count(self):
        self.assertEqual(len(solve('year27','pct','half')[1]),27)
    def test_cash(self):
        self.assertEqual(solve('cash','usd','half')[0]['target_cash_gap'],'1750.00')
    def test_stats(self):
        for s,r in self.data.values():
            x=[float(t['employee']) for t in r]
            self.assertEqual(float(s['peak']),max(x))
            self.assertAlmostEqual(float(s['sd']),(sum(v*v for v in x)/len(x)-(sum(x)/len(x))**2)**.5,delta=.00501)
            self.assertEqual(float(s['last']),x[-1])
    def test_repeat(self):
        self.assertEqual(solve('multi','pct','half'),self.data['multi','pct','half'])
