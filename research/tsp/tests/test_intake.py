import unittest
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
from tsp_research.catalog import ROOT, asof, changes, exception, prices, spx, store
from tsp_research.cli import check, periods

RAW = (ROOT/'fixtures/synthetic.csv').read_bytes()
PAIR = ['C Fund', 'G Fund']


class Intake(unittest.TestCase):
    def bad(self, value):
        with self.assertRaises(ValueError):
            prices(value, PAIR)

    def test_order(self):
        h, a, b = RAW.splitlines()
        self.bad(b'\n'.join([h,b,a]))

    def test_duplicate(self):
        self.bad(RAW+RAW.splitlines()[-1])

    def test_precision(self):
        self.bad(RAW.replace(b'10.1000', b'10.1'))

    def test_bad_nav(self):
        for bad in (b'', b'NaN', b'0.0000', b'-2.0000'):
            self.bad(RAW.replace(b'10.1000', bad))

    def test_schema(self):
        self.bad(RAW.replace(b'G Fund', b'C Fund'))

    def test_prelaunch(self):
        with self.assertRaises(ValueError):
            prices(b'Date,L 2065\n2010-01-01,10.0000', ['L 2065'])

    def test_seed(self):
        r, _ = prices(b'Date,L 2040\n2005-07-29,13.9900', ['L 2040'])
        self.assertFalse(periods(r, 'L 2040', 7, '2024-01-01'))

    def test_trailer(self):
        self.assertTrue(prices(RAW+b',,\n', PAIR)[1])
        self.bad(RAW+b',,\n,,\n')

    def test_revision(self):
        first = prices(RAW, PAIR)[0]
        second = prices(RAW.replace(b'10.1000', b'10.1001'), PAIR)[0]
        self.assertEqual(changes(first, second)['revisions'], [('2024-02-01','C Fund')])

    def test_hash(self):
        with TemporaryDirectory() as t:
            p = Path(t)
            key = store(p, RAW)
            self.assertEqual(key, store(p, RAW))
            (p/key).chmod(0o600)
            (p/key).write_bytes(b'changed')
            with self.assertRaises(ValueError):
                store(p, RAW)

    def test_calendar(self):
        self.assertIn('2022-05-31', spx())
        self.assertEqual(exception('2022-05-31'), 'transition')
        self.assertEqual(exception('2022-06-01'), 'unexplained')

    def test_no_future(self):
        now = datetime(2024,1,1,tzinfo=timezone.utc)
        rows = [dict(observed=now, available=t, revision=i)
                for i,t in enumerate([None, now, now+timedelta(days=1)])]
        self.assertEqual(asof(rows, now)['revision'], 1)

    def test_calendar_return(self):
        d = {'2023-12-29':{'C Fund':10}, '2024-01-31':{'C Fund':11},
             '2024-02-01':{'C Fund':15}}
        self.assertEqual(periods(d,'C Fund',7,'2024-02-01'), {'2024-01':(10,11)})

    def test_reconcile(self):
        self.assertTrue(check(Decimal(10),Decimal(11),Decimal(10)))
        self.assertFalse(check(Decimal(10),Decimal(11),Decimal(9)))

    def test_skip_month(self):
        with self.assertRaises(ValueError):
            periods({'2024-01-31':{'C Fund':10},'2024-03-28':{'C Fund':11}},
                    'C Fund',7,'2024-04-01')

    def test_year_end(self):
        self.assertEqual(periods({'2023-12-29':{'C Fund':10},'2024-12-31':{'C Fund':11}},
                                 'C Fund',4,'2025-01-01'), {'2024':(10,11)})
