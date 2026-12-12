"""Independent checks for the hold. Invented prices, never historical signals."""
import unittest,json,csv
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
from admission import HERE,cpi,calendar
from registry import rows
from rehearse import episode_months
from tsp_research.policy import Frame,C,G,mix
from tsp_research.tactical import replay
from tsp_research.evaluation import paired,holm
from tsp_research.passive import simulate,resets


class Review(unittest.TestCase):
    def test_cpi(self):
        series=cpi()
        self.assertEqual(series['2026-11'],D('336.040'))
        self.assertIsNone(series['2025-10'])
        self.assertEqual(series['2010-12']*D('100')/series['2026-11'],
                         D('21917.9')/D('336.040'))

    def test_closed(self):
        days=dict(calendar())
        self.assertEqual(len(days),4001)
        self.assertEqual(sum(days.values()),34)
        for k in ['2012-10-29','2012-10-30','2018-12-05','2025-01-09']:
            self.assertNotIn(k,days)
        self.assertTrue(days['2017-07-03'])
        self.assertIn('2022-05-27',days)

    def test_registry(self):
        record=list(rows())
        self.assertEqual(len(record),len(set(record)))
        self.assertEqual({a for f,a,s,r,t in record if t=='primary'},{'P1','P2','P3'})
        with (HERE/'trials.csv').open() as h:
            self.assertEqual([tuple(r[1:6]) for r in list(csv.reader(h))[1:]],record)

    def test_hold(self):
        record=json.loads((HERE/'decision.json').read_text())
        self.assertEqual(holm({}),record['family_placeholders'])
        self.assertFalse(record['historical_scoring'])
        self.assertEqual(record['historical_tactical_runs'],0)

    def test_ranges(self):
        idx=list(cpi().values())
        complete=[i for i in range(72) if all(idx[i:i+121])]
        self.assertEqual(len(complete),58)
        self.assertEqual(191//120,1)

    def test_qualification(self):
        r={'trace':[{},dict(day='2011-01-28',route=100),
                    dict(day='2011-02-01',route=80),dict(day='2011-03-01',route=100)],
           'daily':[dict(day='2011-03-01',flow=5)]}
        self.assertEqual(episode_months('P3',r,['2010-12','2011-01','2011-02','2011-03']),[{2}])

    def test_p2_no_selection(self):
        days=['2011-01-03','2011-01-04','2011-01-05']
        f=Frame(days[1],D(90),D(100),False,False,(),())
        def run(last):
            nav={s:{C:D(x),G:D(10)} for s,x in zip(days,[10,10,last])}
            return replay('P2',{f.day:f},nav,days,1000)
        flat,jump=run(10),run(40)
        self.assertEqual(flat['orders'],jump['orders'])
        self.assertEqual(jump['daily'][-1]['shares']['opening'][C]*40-3200,-140)
        self.assertTrue(jump['issues'])
        with self.assertRaises(ValueError):
            paired(flat,jump,days)

    def test_small_drift(self):
        # 89.99% C. A rise of only 0.12% in C with flat G crosses the target.
        c,g=D('8999'),D('1001')
        self.assertLess(c/(c+g),D('.9'))
        self.assertGreater(c*D('1.0012')/(c*D('1.0012')+g),D('.9'))

    def test_prior_exposure(self):
        train=[D('60'),D('61')]
        w=mix(int((sum(train)/len(train)).quantize(1,rounding=ROUND_HALF_UP)))
        self.assertEqual(w[C],61)
        ds=['2011-12-29','2011-12-30','2012-01-03']
        nav={s:{C:D(p),G:D(10)} for s,p in zip(ds,[10,20,20])}
        r=simulate(nav,ds,100,w,orders=resets(ds,w))
        self.assertEqual(r['balance'],161)
        self.assertEqual(r['daily'][-1]['shares']['opening'][C]*20,D('98.21'))

    def test_delayed_reentry(self):
        ds=['2011-01-03','2011-01-07','2011-01-10','2011-01-11','2011-01-14','2011-01-18','2011-01-19']
        nav={s:{C:D(p),G:D(10)} for s,p in zip(ds,[10,10,10,10,10,10,20])}
        signals={s:Frame(s,D(v),D(120),True,False,(D(100),)*38+(D(v),),())
                 for s,v in [(ds[1],90),(ds[4],110)]}
        a,b=[replay('P1',signals,nav,ds,1000,lag=n) for n in (0,1)]
        self.assertEqual(a['balance']-b['balance'],600)
        self.assertEqual(b['events'][-1]['day'],ds[-1])
