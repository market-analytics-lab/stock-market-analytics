import unittest
from datetime import date,timedelta
from demo import windows,orders,wilson,fixture,journal,paycheck,WINDOWS

class Synthetic(unittest.TestCase):
    a=date(2009,1,5)

    def test_intervals(self):
        self.assertEqual(sum(map(len,WINDOWS.values())),6)
        self.assertEqual(set(WINDOWS),{'dH','dL','JH','JL','RH','RL'})
        self.assertEqual(windows('RH',self.a,None,[]),[])

    def test_expiry(self):
        x=fixture()['window_by_known_day']
        self.assertEqual([x[s]['sessions'] for s in ['40','55','62','150']],[10,5,0,0])
        self.assertEqual(x['unknown']['status'],'unknown')
        self.assertEqual(x['62']['status'],'expired')

    def test_censored(self):
        self.assertEqual(windows('JH',self.a,self.a,[self.a])[0]['status'],'censored')
        with self.assertRaises(ValueError):
            windows('JH',self.a,self.a-timedelta(days=1),[])

    def test_lags(self):
        self.assertEqual(fixture()['lag_days'],['2024-06-'+str(i) for i in range(11,15)])

    def test_era(self):
        for k in ('BR1','BR2'):
            with self.assertRaises(ValueError):
                orders(k,legacy=True)
        self.assertEqual(orders('BR3',legacy=True)['moved'],-140)

    def test_trade_direction(self):
        for k in ('BR1','BR2','BR3'):
            self.assertEqual(orders(k,price='10')['moved'],100)
        self.assertEqual([orders(k)['moved'] for k in ('BR1','BR2','BR3')],[100,100,-140])

    def test_budget(self):
        x=fixture()['pay']
        self.assertEqual({v['employee'] for v in x.values()},{600})
        self.assertEqual(x['reserved'],x['spread'])
        self.assertEqual(x['front_loaded']['lost'],240)
        self.assertEqual(paycheck([5]*4)['match'],320)

    def test_binomial(self):
        self.assertAlmostEqual(wilson(8,10)[0],.49016)
        self.assertLess(wilson(400,500)[0],.80)
        with self.assertRaises(ValueError):
            wilson(0,0)

    def test_revision(self):
        f=fixture()
        e=f['journal']
        self.assertEqual(f['threshold_calls'],[False,True])
        self.assertEqual(journal(e[:2]),f['hashes'][:2])
        self.assertNotEqual(journal([dict(e[0],value='89.99'),e[1]])[-1],f['hashes'][1])

    def test_journal_guards(self):
        a,b,c=fixture()['journal']
        for events in ([a,b,a],[b],[dict(a,at='2009-01-05T18:00')],[a,c,b],[a,a]):
            with self.assertRaises(ValueError):
                journal(events)
