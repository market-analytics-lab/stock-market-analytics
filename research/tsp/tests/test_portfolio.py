"""Small invented NAVs and paychecks only."""
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from tsp_research.execution import Order, ET, posting, observable
from tsp_research.ledger import simulate, xirr
from tsp_research.payroll import deferral, schedule, payroll, holidays
from tsp_research.passive import C, G, MIX, compare, resets


def synthetic(days):
    return {d:{C:D(10),G:D(5)} for d in days}


days=['2024-01-29','2024-01-30','2024-01-31','2024-02-01','2024-02-02']
stock={C:100}
safe={G:100}


def ledger(orders=(), **kwargs):
    return simulate(synthetic(days),days,100,stock,orders=orders,**kwargs)


class Payroll(unittest.TestCase):
    def test_match(self):
        for p,amount in [(0,0),(3,60),(4,70),(5,80),(10,80)]:
            x=deferral(D(2000),p,2008)
            self.assertEqual((x['automatic'],x['match']),(20,amount))

    def test_eligibility(self):
        a=deferral(D(1000),10,2026,eligible=False)
        self.assertEqual((a['automatic'],a['match']),(0,0))

    def test_clip(self):
        a=deferral(D(2000),10,2008,D(15480),D(16000))
        self.assertEqual((a['employee'],a['match'],a['missed']),(20,20,60))
        a=deferral(D(2000),10,2008,D(15500),D(16040))
        self.assertEqual((a['employee'],a['match'],a['automatic']),(0,0,20))

    def test_fail_closed(self):
        for rate,added in [(101,0),(-1,0),(10,45999)]:
            with self.assertRaises(ValueError):
                deferral(D(1000),rate,2008,D(0),D(added))

    def test_holiday_and_leap(self):
        self.assertIn(date(2021,12,31),holidays(2022))
        self.assertTrue(any(y=='2021-12-30' for x,y in schedule(2021,'2011-01-14')))
        self.assertIn('2024-02-29',[b for a,b in schedule(2024,'2024-02-29')])
        self.assertEqual(len(schedule(2015)),27)

    def test_year_reset_and_growth(self):
        rows=payroll('2015-01-01','2016-12-31',[],60000,40,growth='.1')
        self.assertEqual(sum(x['basic'] for x in rows[:27]),60000)
        self.assertEqual(sum(x['basic'] for x in rows[27:]),66000)
        self.assertEqual(rows[26]['ytd'],18000)
        self.assertGreater(rows[27]['employee'],0)

    def test_receipt_lag_and_reserve(self):
        args=('2024-01-01','2024-12-31',[],26000,10)
        first=payroll(*args,changes=[('2024-02-01',15)],outside=70)
        late=payroll(*args,changes=[('2024-02-01',15)],receipt_lag=2)
        self.assertEqual(sum(i['pct']-j['pct'] for i,j in zip(first,late)),10)
        self.assertEqual(sum(i['reserve_used'] for i in first),70)

    def test_midyear(self):
        with self.assertRaises(ValueError):
            payroll('2024-02-01','2024-12-31',[],26000)


class Operations(unittest.TestCase):
    def test_noon(self):
        for day,expected in [('2010-11-04','2010-11-04'),('2010-11-05','2010-11-08'),
                             ('2024-01-30','2024-02-01')]:
            nxt={'2010-11-04':'2010-11-05','2010-11-05':'2010-11-08'}.get(day,'2024-02-01')
            self.assertEqual(posting(Order(day+'T12:00','allocate',safe),[day,nxt])[0],expected)

    def test_future(self):
        with self.assertRaises(ValueError):
            ledger([Order(days[1]+'T10:00','allocate',safe,known=days[1]+'T16:00')])

    def test_pending_and_conflict(self):
        a=ledger([Order(days[1]+'T13:00','allocate',safe),
                  Order(days[1]+'T14:00','allocate',stock),
                  Order(days[-1]+'T13:00','allocate',stock)])
        self.assertEqual(a['daily'][1]['requests'][1]['status'],'conflict')
        self.assertEqual(a['daily'][-1]['requests'][0]['status'],'pending')
        self.assertEqual(a['events'][0]['day'],days[2])

    def test_blackout(self):
        ds=['2022-05-25','2022-05-26','2022-06-01']
        a=simulate(synthetic(ds),ds,100,stock,orders=[Order('2022-05-26T09:00','allocate',safe)])
        self.assertEqual(a['daily'][1]['requests'][0]['status'],'blackout')

    def test_unrestricted_before_may(self):
        ds=['2008-04-01','2008-04-02','2008-04-03','2008-04-04']
        orders=[Order(d+'T09:00','allocate',w) for d,w in zip(ds[1:],[safe,stock,MIX['B80']])]
        a=simulate(synthetic(ds),ds,100,stock,orders=orders)
        self.assertEqual(a['events'][-1]['status'],'posted')
        b=simulate(synthetic(ds),ds,100,stock,orders=orders,restricted=True)
        self.assertFalse(b['events'])

    def test_monthly_cap(self):
        ds=['2024-01-26']+days
        orders=[Order(d+'T09:00','allocate',w) for d,w in zip(days,[safe,MIX['B50'],stock,stock])]
        a=simulate(synthetic(ds),ds,100,stock,orders=orders)
        self.assertEqual([e['status'] for e in a['events']],['posted','posted','restricted','posted'])
        orders[2]=Order(days[2]+'T09:00','allocate',safe)
        self.assertEqual(simulate(synthetic(ds),ds,100,stock,orders=orders)['events'][2]['count'],3)

    def test_post_month(self):
        a=ledger([Order('2024-01-31T14:00','allocate',safe)],opening_count=2)
        self.assertEqual(a['events'][0]['count'],1)

    def test_move(self):
        a=ledger([Order(days[1]+'T09:00','transfer',safe,C,dollars='25')])
        self.assertEqual(a['daily'][-1]['shares']['opening'],{C:D('7.5'),G:5})
        self.assertEqual(a['balance'],100)
        b=ledger([Order(days[1]+'T09:00','transfer',safe,C,dollars='101')])
        self.assertEqual(b['events'][0]['status'],'insufficient')

    def test_third_transfer(self):
        a=ledger([Order(days[1]+'T10:00','transfer',safe,C,50),
                  Order(days[2]+'T11:00','transfer',stock,G,50)],opening_count=1)
        self.assertEqual(a['events'][-1]['status'],'restricted')

    def test_bad_weights(self):
        for w in [{C:99},{C:110,G:-10},{'BAD':100},{C:100.0}]:
            with self.assertRaises(ValueError):
                ledger([Order(days[1]+'T09:00','allocate',w)])

    def test_inception(self):
        ds=['2020-06-30','2020-07-01']
        with self.assertRaises(ValueError):
            simulate(synthetic(ds),ds,100,{'L 2065':100})
        self.assertEqual(posting(Order('2020-07-01T10:00','allocate',{'L 2065':100}),ds)[0],ds[-1])

    def test_election_only(self):
        a=ledger([Order(days[1]+'T10:00','elect',safe)])
        self.assertEqual(a['daily'][1]['route'],stock)
        self.assertEqual(a['daily'][2]['route'],safe)
        self.assertEqual(a['daily'][2]['count'],0)
        self.assertEqual(a['daily'][2]['shares']['opening'],{C:10})


class Accounting(unittest.TestCase):
    def test_deposit_close(self):
        data=synthetic(days[:2])
        data[days[1]][C]=D(11)
        p=dict(pay=days[1],post=days[1],employee=20,automatic=1,match=1,flow=22)
        a=simulate(data,days[:2],100,stock,[p])
        self.assertEqual(a['balance'],132)
        self.assertEqual(a['twr'],.1)
        self.assertEqual(a['gains'],10)
        self.assertEqual(sum(b[C] for b in a['daily'][-1]['shares'].values()),12)

    def test_ordering(self):
        p=dict(pay=days[1],post=days[1],employee=20,automatic=1,match=1,flow=22)
        o=[Order(days[1]+'T10:00','allocate',safe)]
        a=ledger(o,pays=[p])
        b=ledger(o,pays=[p],deposits_first=True)
        self.assertIn(C,a['daily'][1]['shares']['employee'])
        self.assertIn(G,b['daily'][1]['shares']['employee'])
        self.assertEqual(a['balance'],b['balance'])

    def test_pending_pay(self):
        p=dict(pay=days[1],post=None,employee=10,automatic=0,match=0,flow=10)
        a=ledger(pays=[p])
        self.assertEqual((a['balance'],a['receivable']),(100,10))
        with self.assertRaises(ValueError):
            compare([a,ledger()])

    def test_missing(self):
        with self.assertRaises(ValueError):
            simulate(synthetic(days[1:]),days,100,stock)

    def test_rebalance(self):
        ds=['2023-12-28','2023-12-29','2024-01-02']
        data=synthetic(ds)
        data[ds[-1]][C]=D(20)
        w=MIX['B50']
        a=simulate(data,ds,100,w,orders=resets(ds,w))
        self.assertEqual(a['balance'],150)
        self.assertEqual(a['daily'][-1]['shares']['opening'],{C:D('3.75'),G:15})

    def test_xirr(self):
        self.assertAlmostEqual(xirr([('2023-01-01',-100),('2024-01-01',110)]),.1)

    def test_prefix(self):
        data=synthetic(days)
        data[days[-1]][C]=D(6)
        a=simulate(data,days,100,stock)
        self.assertEqual(a['drawdown'],.4)
        for i in range(1,len(days)+1):
            self.assertEqual(a['daily'][:i],simulate(data,days[:i],100,stock)['daily'])

    def test_feature_boundary(self):
        t=datetime(2024,1,2,10,tzinfo=ET)
        rows=[('x',t,t,1,'2'),('x',t,t+timedelta(seconds=1),2,'4'),('y',t,None,1,'3')]
        self.assertEqual(observable(rows,t),{'x':2})
        with self.assertRaises(TypeError):
            observable(rows,t)['x']=3

    def test_repeat(self):
        self.assertEqual(ledger(),ledger())

    def test_contribution_limit_replay(self):
        ds=['2023-12-29']+[pay for _,pay in schedule(2024)]
        pay=payroll('2024-01-01','2024-12-31',ds,100000,40)
        result=simulate(synthetic(ds),ds,100,stock,pay)
        self.assertEqual(result['employee'],23000)
        self.assertGreater(sum(p['missed'] for p in pay),0)
        self.assertEqual(result['gains'],0)

    def test_2022_payout(self):
        ds=['2022-05-26','2022-06-01','2022-06-02','2022-06-06']
        args=('2022-01-01','2022-05-31',ds,26000)
        self.assertEqual(payroll(*args)[-1]['post'],'2022-06-01')
        self.assertEqual(payroll(*args,reopen='2022-06-06')[-1]['post'],'2022-06-06')

    def test_pre_modern_transfer(self):
        with self.assertRaises(ValueError):
            posting(Order('2012-01-03T10:00','transfer',safe,C,50),['2012-01-03'])

    def test_session_lag(self):
        request=Order('2024-01-30T10:00','allocate',safe)
        self.assertEqual(posting(request,days,lag=2)[0],'2024-02-01')

    def test_legacy_election(self):
        request=Order('2012-01-03T10:00','elect',stock)
        self.assertEqual(posting(request,['2012-01-03','2012-01-04'])[0],'2012-01-03')

    def test_price_prefix_with_order(self):
        orders=[Order(days[1]+'T10:00','allocate',safe)]
        a=ledger(orders)
        for i in range(2,len(days)+1):
            b=simulate(synthetic(days[:i]),days[:i],100,stock,orders=orders)
            self.assertEqual(b['daily'],a['daily'][:i])
