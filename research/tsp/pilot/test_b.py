from pilot import *
from test_c04 import example,frames
from tsp_research.tactical import replay as legacy
from tsp_research.policy import Frame
import unittest

class Pilot(unittest.TestCase):
    def test_parity(self):
        d,n=example()
        for k in active+['calendar','C-flow']:
            for l in (0,1,3):
                args=(frames(d),n,d,100)
                self.assertEqual(replay(k,*args,lag=l)['ledger_hash'],legacy('P2' if k=='BR3' else k,*args,lag=l)['ledger_hash'])
    def test_signed(self):
        d,n=example()
        n[d[4]][C]=D(300)
        f=Frame(d[1],D(89),D(100),False,False,(),())
        r=replay('BR3',{d[1]:f},n,d,100,lag=2)
        self.assertLess(trades(r,n)[0]['signed_C'],0)
        self.assertEqual(r['events'][0]['day'],d[4])
    def test_missing(self):
        d,n=example()
        f=Frame(d[1],None,None,True,True,(),())
        for k in active:self.assertFalse(replay(k,{d[1]:f},n,d,100)['events'])
    def test_held(self):
        d,n=example()
        with self.assertRaises(ValueError): replay('P2',frames(d),n,d,100)
    def test_missed(self):
        d,n=example()
        f=Frame(d[1],D(89),D(100),False,False,(),())
        r=replay('BR3',{d[1]:f,d[2]:replace(f,day=d[2])},n,d,100,miss='first')
        self.assertEqual([o.at[:10] for o in r['orders']],[d[3]])
    def test_lags(self):
        d,n=example()
        f=Frame(d[1],D(89),D(100),False,False,(),())
        for i in range(4):
            r=replay('BR3',{d[1]:f},n,d,100,lag=i)
            self.assertEqual(r['events'][0]['day'],d[2+i])
