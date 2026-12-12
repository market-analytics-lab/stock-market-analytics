import unittest, tempfile, json
from pathlib import Path
from decimal import Decimal as D
import numpy as np
from tsp_research.evaluation import (paired,metrics,budget_check,gate,holm,bootstrap,concentration,
                                     monthly,rolling,underwater)
from tsp_research.ledger import simulate
from tsp_research.passive import C,G
from tsp_research.execution import Order
from tsp_research.payroll import payroll


class Measurement(unittest.TestCase):
    def setUp(self):
        self.days=['2007-12-31','2008-01-31','2008-02-29','2008-03-31']
        self.nav={s:{C:D(x),G:D(10)} for s,x in zip(self.days,[10,8,10,9])}
        self.a=simulate(self.nav,self.days,100,{C:100})
        self.b=simulate(self.nav,self.days,100,{G:100})
        self.args=self.days,self.nav,monthly(self.a,self.days)[0],np.zeros(3)

    def test_scores(self):
        x=paired(self.a,self.b,self.days)
        np.testing.assert_allclose(x['R'],[-.04,0,-.01])
        self.assertAlmostEqual(x['W'].mean(),4*np.log(.9))
        self.assertEqual(x['wealth'],-10)
        self.assertEqual(x['matched'],3)

    def test_risk(self):
        x=metrics(self.a,*self.args)
        self.assertEqual(x['spells'],[(0,2,False),(2,3,True)])
        self.assertAlmostEqual(x['msd'],.05/3)
        self.assertAlmostEqual(x['downside'],np.sqrt(.05/3))
        self.assertAlmostEqual(x['sharpe'],np.sqrt(12)*(-.05/3)/np.std([-.2,.25,-.1],ddof=1))
        self.assertAlmostEqual(x['sortino'],np.sqrt(12)*(-.05/3)/np.sqrt(.05/3))
        self.assertAlmostEqual(x['calmar'],self.a['cagr']/.2)
        self.assertEqual((x['rebound'],x['upside'],x['c_weight']),(1,1,1))
        self.assertIsNone(x['real'])
        self.assertEqual(metrics(self.b,*self.args)['g_fraction'],1)

    def test_turnover(self):
        r=simulate(self.nav,self.days,100,{C:100},orders=[Order(self.days[1]+'T10:00','allocate',{G:100})])
        x=metrics(r,*self.args,bps=10)
        self.assertEqual((x['turnover'],x['switched'],x['transfers']),(1,80,1))
        self.assertAlmostEqual(x['cost_overlay'],79.92)

    def test_cpi(self):
        pay=payroll('2008-01-01',self.days[-1],self.days,'1000',calendar={2008:[('2008-01-01',self.days[1])]})
        r=simulate(self.nav,self.days,100,{G:100},pay)
        x=metrics(r,*self.args,cpi=dict(zip(self.days,[1,2,3,4])))
        self.assertEqual(x['real'],dict(wealth=62.5,contributions=75,gain=-112.5))

    def test_breaks(self):
        with self.assertRaises(ValueError):
            monthly(self.a,self.days[::2])
        with self.assertRaises(ValueError):
            paired(dict(self.a,issues=['execution']),self.b,self.days)
        with self.assertRaises(ValueError):
            underwater([1,-1])

    def test_rolling(self):
        called=[]
        def restart(a,b):
            called.append((a,b))
            return b-a
        x=rolling(list(range(301)),restart)
        self.assertEqual(x[5]['count'],241)
        self.assertEqual(x[5]['win'],1)
        self.assertEqual(x[10]['disjoint'],2)
        self.assertNotIn('win',x[10])
        self.assertEqual(x[30]['count'],0)
        self.assertEqual(len(called),241+181+121+61)

    def test_savings(self):
        ds=['2008-01-31','2008-02-29','2008-03-31']
        pairs=[(s[:8]+'01',s) for s in ds]
        def trial(changes):
            return payroll('2008-01-01',ds[-1],ds,'30000',changes=changes,outside='500',calendar={2008:pairs})
        a=trial([('2008-01-12',15),('2008-02-12',10)])
        b=trial([('2007-12-10',15),('2008-01-12',10)])
        self.assertEqual([x['pct'] for x in a],[10,15,10])
        self.assertEqual(sum(x['flow'] for x in a),sum(x['flow'] for x in b))
        self.assertEqual(a[-1]['outside_remaining'],0)
        self.assertTrue(budget_check(a,b)["matched"])
        self.assertTrue(budget_check(a,b)["full_match"])
        self.assertFalse(sum(x['missed'] for x in a))


class Inference(unittest.TestCase):
    def test_joint(self):
        a=np.arange(120,dtype=float)
        scores=np.column_stack((a,2*a,-a,np.ones(120)))
        with tempfile.TemporaryDirectory() as folder:
            for length in [6,12,24]:
                p=Path(folder)/str(length)
                result=bootstrap(scores,length,p)
                self.assertEqual(len(list(p.glob('*.json'))),40)
                self.assertEqual(json.loads((p/'9999.json').read_text())['next_draw'],9999)
                self.assertEqual(result['floor'],1)
                self.assertEqual(result['p'],[.0001,.0001,1])
                self.assertAlmostEqual(result['ci'][0][1],2*result['ci'][0][0])
                self.assertAlmostEqual(result['ci'][0][2],-result['ci'][1][0])

    def test_holm(self):
        self.assertEqual(holm({'P3':.01,'P2':.03}),{'P3':.03,'P2':.06,'P1':1})
        self.assertEqual(holm({'P3':.02,'P2':.021,'P1':.022})['P1'],.06)

    def test_fragile(self):
        self.assertTrue(concentration([4,-1,-1],[[0],[1]])['fragile'])

    def test_gates(self):
        a=dict(msd=.008,upside=.85,balance=101,max_dd=.2)
        b=dict(msd=.01,upside=1,balance=100,max_dd=.2)
        opts=dict(adjusted=.05,effect=.0025,upper=.01,floor=-.004,months=120,
                  episodes=5,fragile=False,late=1,delay=1,block6=1,block24=1,clean=True)
        self.assertTrue(gate('P1',a,b,**opts)['advance'])
        self.assertFalse(gate('P1',a,b,**dict(opts,floor=-.005))['advance'])
        self.assertEqual(gate('P2',a,b,**opts)['failed'],['real','activation'])
        self.assertTrue(gate('P3',a,b,real_median=1,activated=True,**opts)['advance'])
        for k,v in [('late',0),('months',119),('episodes',4),('adjusted',.051),('clean',False)]:
            self.assertFalse(gate('P1',a,b,**dict(opts,**{k:v}))['advance'])
