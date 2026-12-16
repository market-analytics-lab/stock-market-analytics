import unittest
from unittest.mock import patch
from matched import *
from plan import solve

def fake(y,active=()):
    return {(t,m):(date(t,m,20),t==y and m in active,date(y-1,1,1),0,1)
            for t in (y-1,y) for m in range(1,13)}

class Checks(unittest.TestCase):
    def plan(self,y=2006,active=(),unit='pct',lag=0,arm='half'):
        return elections(y,fake(y,active),unit,lag,arm,True)
    def test_bp2_parity(self):
        # Map BP2 checks to a synthetic year with the same weekday/holiday layout.
        with patch('matched.schedule',lambda y:schedule(y,'2026-01-09')):
            for unit in ('pct','usd'):
                for arm in ('steady','half'):
                    for active,name in [((),'none'),((2,5,8),'multi')]:
                        _,ref=solve(name,unit,arm)
                        got=elections(2026,fake(2026,active),unit,0,arm,False)
                        self.assertEqual([r['election'] for r in got],[r['election'] for r in ref])
    def test_bp2_27(self):
        with patch('matched.schedule',lambda y:schedule(y,'2026-01-02')):
            _,ref=solve('year27','pct','half')
            got=elections(2026,fake(2026,(2,5,8)),'pct',0,'half',False)
            self.assertEqual([r['election'] for r in got],[r['election'] for r in ref])
    def test_not_current(self):
        self.assertTrue(all(r['observed'].month!=r['filed'].month for r in self.plan()))
    def test_month_only(self):
        a,b,c=date(2005,1,5),date(2005,1,10),date(2005,1,31)
        self.assertFalse(months({a:100,b:80,c:91})[2005,1][1])
        self.assertEqual(months({a:100,b:80,c:90})[2005,1][1:3],(True,a))
    def test_tail(self):
        old=self.plan()
        changed=self.plan(active=(7,8,9,10,11))
        prefix=lambda rs:[r for r in rs if r['filed']<date(2006,8,1)]
        self.assertEqual(prefix(old),prefix(changed))
        self.assertNotEqual(old,changed)
    def test_prefix(self):
        x={date(2005,i,25):100-i for i in range(1,13)}
        self.assertEqual(months(x)[2005,10],months({d:v for d,v in x.items() if d.month<=10})[2005,10])
    def test_boost_limit(self):
        x=self.plan(active=range(1,13))
        self.assertEqual(sum(r['boost'] for r in x),1050)
        self.assertEqual(x[-1]['ytd'],len(x)*350+2100)
    def test_lag(self):
        self.assertEqual(slot(date(2006,4,9),2)[:2],(date(2006,3,10),date(2006,4,7)))
        self.assertEqual([r['payday'] for r in self.plan()],[r['payday'] for r in self.plan(lag=2)])
    def test_grid(self):
        for u in ('usd','pct'):
            x=self.plan(unit=u)
            self.assertTrue(all(r['employee']==r['election']*(35 if u=='pct' else 1) for r in x))
            self.assertEqual(x[-1]['employee'],1400)
    def test_caps(self):
        for y in range(2006,2011):
            x=self.plan(y)
            self.assertTrue(all(r['cap_room']>=r['future_match_floor'] and r['gross_left']>=0 for r in x))
            self.assertEqual(x[-1]['cap_room'],LIMITS[y][0]-350*len(x)-2100)
        with patch.dict(LIMITS,{2006:(9000,44000)}),self.assertRaises(ValueError):self.plan()
    def test_match(self):
        x=self.plan()
        self.assertEqual(stats(x)['match'],len(x)*(105+70/2))
        self.assertEqual(stats(x)['automatic'],len(x)*35)
    def test_unmatched(self):
        a,b=self.plan(),self.plan()
        b[-1]['employee']-=1
        with self.assertRaises(ValueError):reconcile(a,b)
    def test_cash_short(self):
        x=self.plan(2010)
        x[0]['employee']=4000
        with self.assertRaisesRegex(ValueError,'cash'):value(2010,x,{date(2009,12,31):1,END:1},{},False)
    def test_delayed_post_tax_and_interest(self):
        x=self.plan(2010)
        a,b=date(2010,12,28),date(2010,12,29)
        v,_=value(2010,x,{date(2009,12,31):1,a:2,END:3},{b:.01},False)
        self.assertEqual(x[0]['posted'],a)
        self.assertAlmostEqual(v['cash'],420*1.008)
        self.assertAlmostEqual(v['household'],420*1.008+.8*(len(x)*525+2100)*1.5)
        self.assertEqual(v['max_dd_pct'],0)
    def test_unit_drawdown(self):
        x=self.plan(2010)
        v,_=value(2010,x,{date(2009,12,31):1,date(2010,12,30):2,END:1},{},False)
        self.assertAlmostEqual(v['max_dd_pct'],50*(1-420/v['household']/(2-420/v['household'])))
    def test_group(self):
        d=lambda y:date(y,1,1)
        self.assertEqual(merge([(d(1),d(3),False,True),(d(2),d(5),True,False),(d(4),d(6),False,False)]),[[d(1),d(6),True,True]])
    def test_censor(self):
        a,b=date(2009,1,1),date(2009,5,5)
        row=dict(year=2010,flag=1,peak=a,observed=b,boost=175)
        self.assertTrue(intervals([row],{a:5,b:3})[0][2])
        self.assertFalse(intervals([row],{a:5,b:3,END:5})[0][2])
    def test_stat_gate(self):
        self.assertEqual(inference([1]*19)['status'],'withheld')
        self.assertEqual(inference([1]*20)['3']['p'],.0001)
        self.assertEqual(inference([0]*20)['6']['p'],1)
    def test_replay(self):
        self.assertEqual(inference(range(20)),inference(range(20)))
    def test_boundary(self):
        with self.assertRaises(ValueError):months({date(2011,1,1):99})
