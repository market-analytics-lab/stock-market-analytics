import unittest
from datetime import date,timedelta
from decimal import Decimal as D
from swings import detect,life,spells


def tape(p):
    return detect([date(2000,1,1)+timedelta(days=i) for i in range(len(p))],list(map(lambda x:D(str(x)),p)))


class Causal(unittest.TestCase):
    def test_threshold(self):
        self.assertFalse(tape([100,107.99,100]))
        self.assertEqual(tape([100,92])[0]['direction'],'high')
        self.assertEqual(tape([100,108])[0]['direction'],'low')

    def test_ties(self):
        e=tape([100,100,108,109,109,100])
        self.assertEqual([(r['ix'],r['at']) for r in e],[(0,2),(3,5)])

    def test_size(self):
        self.assertEqual(tape([100,116,105])[-1]['size'],'L')
        self.assertEqual(tape([100,84,92])[-1]['size'],'L')
        self.assertEqual(tape([100,85,92])[-1]['size'],'S')

    def test_prefix(self):
        p=[100,108,120,112,105,90,98,108,98,70,80,81]
        full=tape(p)
        for i in range(1,len(p)):
            self.assertEqual(tape(p[:i]),[r for r in full if r['at']<i])
            self.assertEqual(tape(p[:i]),[r for r in tape(p[:i]+[900,1]) if r['at']<i])

    def test_bad(self):
        for v in [0,-1,'NaN','Infinity']:
            with self.assertRaises(ValueError):
                tape([100,v])
        with self.assertRaises(ValueError):
            detect([date(2000,1,1),date(2000,1,9)],[D(10)]*2)

    def test_clock(self):
        r=list(spells(tape([100,101,108,116,110,105]),date(2000,1,10)))
        self.assertEqual((r[0]['wait'],r[1]['wait'],r[1]['next_size']),(3,4,None))

    def test_life(self):
        a=list(life([dict(wait=w,next_size=s) for w,s in [(7,'S'),(9,'L'),(8,None)]]))
        self.assertEqual([r['risk'] for r in a],[3,1])
        self.assertAlmostEqual(a[-1]['inc_L'],2/3)

import numpy as np
from score import predict,counts,smooth,holm,uncertainty,landmarks,markov


class Forecast(unittest.TestCase):
    def test_smoothing(self):
        self.assertEqual(smooth({'SL':1,'SS':2},'S'),.4)

    def test_repeated(self):
        self.assertEqual(counts([dict(id=1,y=2)]*50),{'L':1,'S':0})

    def test_holm(self):
        a={'a':dict(p=.03),'b':dict(p=.01),'c':dict(p=1)}
        holm(a)
        self.assertEqual([r['adjusted'] for r in a.values()],[.06,.03,1])

    def test_cluster(self):
        self.assertIsNone(uncertainty(dict.fromkeys(range(38),1)))
        self.assertEqual(uncertainty(dict.fromkeys(range(40),1))['ci'],[1.,1.])

    def test_probability(self):
        train=[dict(y=i%3,x=[1]*12,stop=13) for i in range(60)]
        p=predict(train,train[:2])
        for v in p.values():
            np.testing.assert_allclose(v.sum(1),1)
            np.testing.assert_allclose(v[:,1],v[:,2])
        np.testing.assert_allclose(p['B0'],1/3)

    def test_features(self):
        days=[date(1990,1,1)+timedelta(days=i) for i in range(1000)]
        prices=[D(x) for x in ([100]*400+[120]*20+[90]*20+[110]*560)]
        e=detect(days,prices)
        a=list(landmarks(days,prices,list(spells(e,days[-1]))))
        self.assertEqual(a[0]['t'],days[440])
        self.assertEqual(a[0]['x'][8],0)
        self.assertEqual(a[-1]['t']+timedelta(days=91)<=days[-1],True)
        prices[441:]=[D(70)]*559
        b=list(landmarks(days,prices,list(spells(detect(days,prices),days[-1]))))
        self.assertEqual(a[0]['x'],b[0]['x'])
        self.assertNotEqual(a[0]['y'],b[0]['y'])

    def test_cell_clock(self):
        a=tape([100,120,100,120,100,120])
        self.assertEqual(sum(markov(a,a[3]['confirmed']).values()),0)
        self.assertEqual(sum(markov(a,a[4]['confirmed']).values()),2)
