"""Synthetic fixtures. No external data or historical evaluation prices."""
from datetime import datetime, date, timedelta
from dataclasses import asdict, replace
from decimal import Decimal as D
import json
import unittest
from tsp_research.policy import Frame, State, frames, decide, ET, C, G, outcome
from tsp_research.tactical import replay
from tsp_research.payroll import payroll
from tsp_research.passive import compare

def stamp(s,h=20):
    return datetime.fromisoformat(s).replace(tzinfo=ET,hour=h)


def f(s='2008-06-02',p=90,w=True,m=True):
    return Frame(s,D(p),D(100),w,m,(D(100),)*42+(D(p),),(D(100),)*9+(D(p),))


def path(days,fs,arm='P2',prices=None,pays=(),**kw):
    nav={s:{C:D(p),G:D(10)} for s,p in zip(days,prices or [10]*len(days),strict=True)}
    return replay(arm,{x.day:x for x in fs},nav,days,1000,pays,**kw)


days=['2008-06-0'+str(i) for i in range(2,7)]+['2008-06-09','2008-06-10']


class Clock(unittest.TestCase):
    def test_short_week(self):
        cal=['2008-03-19','2008-03-20','2008-03-24']
        seq=list(frames(cal,[(s,stamp(s),5) for s in cal],cal[1]))
        self.assertEqual([x.weekly for x in seq],[False,True])
        self.assertFalse(seq[-1].monthly)

    def test_no_inferred_terminal(self):
        with self.assertRaises(ValueError):
            list(frames(days,[],days[-1]))

    def test_revision(self):
        obs=[(days[0],stamp(days[0]),110),(days[1],stamp(days[1]),80)]
        base=list(frames(days,obs,days[1]))
        obs.append((days[0],stamp(days[1]),70))
        rev=list(frames(days,obs,days[1]))
        self.assertEqual(base[0],rev[0])
        self.assertEqual((base[1].high,rev[1].high),(110,80))

    def test_gap_and_late(self):
        obs=[(days[0],stamp(days[0],21),10),(days[1],stamp(days[1]),8)]
        a,b=list(frames(days,obs,days[1]))
        self.assertEqual(decide('P2',State(),a,80,80)[2],'abstain')
        self.assertEqual(b.high,10)
        obs[0]=(days[0],None,10)
        self.assertIsNone(list(frames(days,obs,days[1]))[-1].high)

    def test_bad(self):
        for value in ('NaN',-1,0,'Infinity',11):
            with self.assertRaises(ValueError):
                list(frames(days,[(days[0],stamp(days[0]),v) for v in (10,value)],days[0]))

    def test_incomplete_month(self):
        a=replace(f(),monthly=False,weekly=False)
        for arm in ['B10','P1','P3']:
            self.assertEqual(decide(arm,State(),a,80,80)[2],'idle')

    def test_missing_window(self):
        for arm in ['B10','P1']:
            for window in [(),(None,)*43]:
                a=replace(f(),weeks=window,months=window)
                self.assertEqual(decide(arm,State(),a,80,80)[2],'abstain')

    def test_every_prefix(self):
        # Weekly/monthly transitions, prices, trailing partial week, orders and fills.
        ds=[str(date(2007,1,1)+timedelta(i)) for i in range(500) if i%7<5]
        obs=[(s,stamp(s),100 if i%29<14 else 70) for i,s in enumerate(ds)]
        live=ds[-23:-1]
        prices=[10+i%5 for i in range(len(live))]
        def tape(end,items):
            return [x for x in frames(ds,items,end) if x.day>live[0]]
        full=tape(live[-1],obs)
        for i,s in enumerate(live):
            mutated=[(d,t,v if d<=s else 999) for d,t,v in obs]
            self.assertEqual(tape(live[-1],mutated)[:i],full[:i])
            part=tape(s,[o for o in obs if o[0]<=s])
            self.assertEqual(part,full[:i])
            for arm in ['B10','P1','P2','P3']:
                a=path(live,full,arm,prices,lag=1)
                b=path(live[:i+1],part,arm,prices[:i+1],lag=1)
                c=path(live,full,arm,prices[:i+1]+[200]*(len(live)-i-1),lag=1)
                self.assertEqual(a['trace'][:i+1],b['trace'])
                self.assertEqual(b['trace'],c['trace'][:i+1])
                self.assertEqual(a['orders'][:len(b['orders'])],b['orders'])


class Policy(unittest.TestCase):
    def test_ties(self):
        self.assertEqual(decide('B10',State(),f(p=100),80,80)[:2],(0,0))
        self.assertEqual(decide('P1',State(),f(p=100),80,80)[:2],(100,None))
        self.assertEqual(decide('B10',State(),f(p=101),80,80)[:2],(100,100))

    def test_exact_average(self):
        x=replace(f(p=50),weeks=tuple(map(D,range(12,51))))
        self.assertEqual(x.trend(39,True),39*(50-31))
        self.assertEqual(f().trend(10,False),-90)

    def test_january(self):
        s=State(regime=40)
        for d,expected in [('2008-12-26',None),('2009-01-02',40),('2009-01-09',None),
                           ('2010-01-08',40)]:
            self.assertEqual(decide('P1',s,f(d),42,80)[0],expected)

    def test_reversal(self):
        s=State()
        self.assertEqual([decide('P1',s,f(p=p),80,80)[0] for p in [90,90,101,90]],[40,None,100,40])

    def test_retry(self):
        s=State(regime=40)
        outcome(s,'weekly',40,False,'')
        self.assertEqual(decide('P1',s,f(),80,80)[0],40)
        outcome(s,'weekly',40,False,'')
        self.assertEqual(decide('P1',s,f(p=105),80,80)[0],100)

    def test_rungs(self):
        for arm,t in [('P2',10),('P2-8',8),('P2-12',12)]:
            for loss,p in [(t-1,None),(t,90),(t+9,90),(t+10,100)]:
                self.assertEqual(decide(arm,State(),f(p=100-loss),80,80)[0],p)

    def test_route_threshold(self):
        for arm,t in [('P3',10),('P3-8',8),('P3-12',12)]:
            self.assertEqual(decide(arm,State(),f(p=100-t),80,80)[:2],(None,100))
            self.assertEqual(decide(arm,State(),f(p=101-t),80,100)[:2],(None,80))

    def test_depleted(self):
        for weight in [90,95,100]:
            s=State()
            self.assertIsNone(decide('P2',s,f(),weight,80)[0])
            self.assertEqual(s.rung,90)
            self.assertIsNone(decide('P2',s,f(),75,80)[0])

    def test_persistence(self):
        s=State(episode='2008-05-01',rung=90)
        b=State(**json.loads(json.dumps(asdict(s))))
        for p in [98,87,80,100,90]:
            self.assertEqual(decide('P2',s,f(p=p),85,80),decide('P2',b,f(p=p),85,80))
            self.assertEqual(s,b)

    def test_no_annual_during_episode(self):
        s=State(episode='2008-05-01',rung=90)
        self.assertIsNone(decide('P2',s,f('2008-12-31',96),90,80)[0])
        self.assertEqual(decide('P2',State(),f('2008-12-31',96),90,80)[0],80)

    def test_calendar(self):
        s=State()
        self.assertEqual([decide('calendar',s,f('2008-'+m+'-30'),84,80)[0]
                          for m in ('06','07','09','12')],[90,None,100,80])


class Events(unittest.TestCase):
    def test_jump(self):
        r=path(days,[f(days[1],79)])
        self.assertEqual(len(r['orders']),1)
        self.assertEqual(r['orders'][0].weights,{C:100})
        self.assertEqual(r['events'][0]['day'],days[2])
        self.assertEqual(r['trace'][1]['weight'],80)

    def test_bounce(self):
        r=path(days,[f(d,p) for d,p in zip(days[1:],[90,97,88,80,100,99])])
        self.assertEqual([x.weights.get(C) for x in r['orders']],[90,100,80])
        self.assertEqual(r['balance'],1000)

    def test_rejected_recheck(self):
        ds=['2008-06-26','2008-06-27','2008-06-30','2008-07-01']
        r=path(ds,[f(ds[1]),f(ds[2])],opening_count=2)
        self.assertEqual([e['status'] for e in r['events']],['restricted','posted'])
        self.assertEqual(r['trace'][2]['state']['rung'],0)
        self.assertEqual(r['trace'][3]['state']['rung'],90)
        self.assertEqual(len(path(ds,[f(ds[1]),f(ds[2],99)],opening_count=2)['orders']),1)

    def test_delayed(self):
        r=path(days,[f(d) for d in days[1:]],lag=3)
        self.assertEqual([e['day'] for e in r['events']],[days[5]])
        self.assertEqual(r['trace'][4]['state']['rung'],0)

    def test_adverse_post(self):
        r=path(days,[f(days[1])],prices=[10,10,40,40,40,40,40])
        self.assertTrue(r['issues'])
        self.assertEqual(len(r['orders']),1)

    def test_modern(self):
        ds=['2022-05-25','2022-05-26','2022-06-01','2022-06-02']
        r=path(ds,[f(ds[1])],'B10')
        self.assertEqual([x['route'] for x in r['trace']],[80,80,80,0])
        self.assertEqual(r['events'][0]['day'],ds[2])

    def test_pay(self):
        ds=['2008-12-31','2009-01-02','2009-01-05','2009-01-06']
        pay=payroll('2009-01-01',ds[-1],ds,'26000',calendar={2009:[('2008-12-15',ds[2])]})
        a,b=[path(ds,[f(ds[1])],arm,pays=pay) for arm in ['P3','C-flow']]
        compare([a,b])
        self.assertEqual(a['events'],[])
        self.assertEqual(a['daily'][0]['shares']['opening'],a['daily'][-1]['shares']['opening'])
        for k in ['employee','automatic','match']:
            self.assertEqual(a['daily'][-1]['shares'][k],{C:pay[0][k]/10})
        with self.assertRaises(ValueError):
            compare([a,path(ds,[])])

    def test_reproducible(self):
        a,b=[path(days,[f(days[1])]) for _ in range(2)]
        self.assertEqual(a,b)

    def test_recovery_during_pending(self):
        r=path(days,[f(days[1]),f(days[2],100),f(days[3],100)],lag=1)
        self.assertEqual([o.weights[C] for o in r['orders']],[90,80])
        self.assertEqual(r['trace'][-1]['weight'],80)

    def test_pending_reversal(self):
        r=path(days,[f(days[1]),f(days[2],101),f(days[3],101)],'P1',lag=1)
        self.assertEqual([o.weights[C] for o in r['orders']],[40,100])

    def test_stale_gap(self):
        r=path(days,[replace(f(days[1]),high=None)])
        self.assertFalse(r['orders'])
        self.assertEqual(r['trace'][1]['actions'][0][0],'abstain')

    def test_b10_drift_and_retry(self):
        s=State()
        self.assertEqual(decide('B10',s,f(),80,80)[:2],(0,0))
        self.assertEqual(decide('B10',s,f(),1,0)[:2],(None,None))
        outcome(s,'monthly',0,False,'')
        self.assertEqual(decide('B10',s,f(),1,0)[:2],(0,None))

    def test_prelimit(self):
        ds=['2008-04-01','2008-04-02','2008-04-03']
        self.assertEqual(path(ds,[f(ds[1])],opening_count=2)['events'][0]['status'],'posted')
        self.assertEqual(path(ds,[f(ds[1])],restricted=True)['events'],[])

    def test_calendar_supersession(self):
        ds=['2008-06-27','2008-06-30','2008-07-01','2008-09-30','2008-10-01']
        r=path(ds,[f(ds[1]),f(ds[3])],'calendar',miss=ds[2])
        self.assertEqual([o.weights for o in r['orders']],[{C:100}])
