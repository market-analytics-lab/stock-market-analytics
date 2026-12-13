import unittest
from datetime import timedelta
from tsp_research.policy import Frame
from tsp_research.execution import Order,posting,allowed
from study import (D,C,G,forward,spell,clusters,whip,gate,date,study,posted)


def example(n=100,start=date(2009,1,15)):
    days=[str(start+timedelta(days=i)) for i in range(2*n)
          if (start+timedelta(days=i)).weekday()<5][:n]
    return days,{s:{C:D(100),G:D(100)} for s in days}


def frames(days):
    fs={}
    for i,p in [(1,110),(6,90),(11,90),(16,110)]:
        fs[days[i]]=Frame(days[i],D(p),D(110),True,False,(D(100),)*38+(D(p),),())
    return fs


class Clocks(unittest.TestCase):
    def setUp(self):
        self.d,self.n=example()

    def test_episode(self):
        r=study(self.n,frames(self.d))
        self.assertEqual([e['fill'] for e in r['events']],[self.d[7],self.d[17]])
        self.assertEqual(r['spells'][0]['sessions'],10)
        self.assertEqual(r['events'][0]['first'],self.d[8])
        self.assertEqual(r['events'][0]['end'],self.d[70])
        self.assertEqual(r['reference']['return']['no_switch'],[0,1])

    def test_blocked_return(self):
        d,n=example(100,date(2009,1,5))
        r=study(n,frames(d))
        self.assertEqual(r["orders"][-1]["status"],"restricted")
        self.assertEqual(r["reentry"]["n"],0)

    def test_delay(self):
        o=Order(self.d[4]+'T10:00','allocate',{G:100},known=self.d[3]+'T20:00')
        self.assertEqual(posting(o,self.d,2)[0],self.d[6])

    def test_restricted(self):
        self.assertFalse(allowed('2008-05-01',2,{G:80,C:20},{G:20,C:80}))
        self.assertTrue(allowed('2008-04-30',2,{G:80,C:20},{G:20,C:80}))
        self.assertTrue(allowed('2008-05-01',2,{G:20,C:80},{G:80,C:20}))

    def test_censor(self):
        self.n[self.d[44]][C]=D(70)
        self.assertIsNone(forward(self.d,self.n,37,'exit')['success'])

    def test_exit_edge(self):
        self.n[self.d[63]][C]=D(90)
        self.assertTrue(forward(self.d,self.n,0,'exit')['success'])
        self.n[self.d[63]][C]=D('90.01')
        self.assertFalse(forward(self.d,self.n,0,'exit')['success'])

    def test_tie(self):
        self.assertFalse(forward(self.d,self.n,0,'return')['success'])
        self.n[self.d[63]][G]=D(99)
        self.assertEqual(forward(self.d,self.n,0,'return')['spread'],D('.01'))

    def test_gap(self):
        del self.n[self.d[2]]
        with self.assertRaises(KeyError):
            forward(self.d,self.n,0,'exit')

    def test_whip(self):
        self.assertTrue(whip(1,22,40))
        self.assertFalse(whip(1,23,40))
        self.assertIsNone(whip(1,None,22))

    def test_recovery(self):
        self.n[self.d[1]][C]=D(80)
        marks={s:(D(v),D('.4')) for s,v in zip(self.d,[100,92,100])}
        r=spell(self.d,self.n,marks,0,2)
        self.assertEqual(r['cushion'],D('.12'))
        self.assertAlmostEqual(float(r['participation']),8/92/.25)
        self.assertEqual(r['net'],0)

    def test_open(self):
        d,n=example(12)
        r=study(n,frames(self.d))
        self.assertIsNone(r['spells'][0]['restored'])
        self.assertEqual(r['reentry']['n'],0)

    def test_mutation(self):
        a=study(self.n,frames(self.d))
        self.n[self.d[81]][C]=D(999)
        b=study(self.n,frames(self.d))
        self.assertEqual(a['events'],b['events'])
        self.assertEqual(a['spells'],b['spells'])

    def test_matched(self):
        self.n[self.d[17]][C]=D(120)
        a=study(self.n,frames(self.d))
        self.assertAlmostEqual(float(a['spells'][0]['net']),-.12)
        self.assertEqual(a['spells'][0]['shadow'],D('.2'))

    def test_gate(self):
        self.assertFalse(gate(29,21,22))
        self.assertTrue(gate(41,21,20))
        self.assertFalse(gate(40,19,21))

    def test_overlap(self):
        self.assertEqual(clusters([(1,4),(6,9),(4,6),(10,11)]),[[1,9],[10,11]])

    def test_repeat(self):
        self.assertEqual(study(self.n,frames(self.d)),study(self.n,frames(self.d)))

    def test_ledger_two_sessions(self):
        from tsp_research.ledger import simulate
        o=Order(self.d[4]+'T10:00','allocate',{G:100},known=self.d[3]+'T20:00')
        r=simulate(self.n,self.d,100,{C:100},[],[o],lag=2)
        self.assertEqual(r['events'][0]['day'],self.d[6])
        self.assertEqual(r['events'][0]['status'],'posted')
        self.assertEqual(r['balance'],100)
