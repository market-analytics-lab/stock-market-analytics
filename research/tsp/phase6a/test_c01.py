import io
import re
import unittest
from pathlib import Path
from timing import A, DAY, RULES, audit, fixture, grid, stamp


class Timing(unittest.TestCase):
    def setUp(self):
        self.cal = fixture()

    def run_case(self, d=0, i=0, **kw):
        t = stamp(A+d*DAY,20)
        return audit(A, RULES[i], t, kw.pop('receipt',t), self.cal,
                     kw.pop('cutoff',max(self.cal)), **kw)

    def test_source(self):
        src = (Path(__file__).resolve().parents[3]/'spx-turning-points.js').read_text()
        part = src.split('const rules = Object.freeze({')[1].split('});')[0]
        found = []
        for key, body in re.findall(r'(\w+): \[(.*?)\]',part,re.S):
            for dest,l,h in re.findall(r'next: "(\w+)", startDays: (\d+), endDays: (\d+)',body):
                found.append((key,dest,int(l),int(h)))
        self.assertEqual(found,RULES)
        self.assertEqual(len(found),6)
        self.assertIn('204 is not modeled',src)

    def test_edges(self):
        self.assertEqual([self.run_case(i)['slots'] for i in (0,7,8,9,10,14,365)], [3,3,2,1,0,0,0])

    def test_separate(self):
        self.assertEqual([self.run_case(14,i)['status'] for i in [0,1]],['expired','full'])

    def test_weekend(self):
        self.assertEqual(self.run_case(5)['forecast'],stamp(A+7*DAY,20))

    def test_federal(self):
        self.assertEqual(self.cal[A+28*DAY],(True,False,False))
        self.assertEqual(self.run_case(28,1)['posting'],A+29*DAY)

    def test_closed_access(self):
        self.assertEqual(self.run_case(44,3)['posting'],A+46*DAY)

    def test_receipt(self):
        self.assertEqual(self.run_case(receipt=stamp(A+8*DAY,21))['slots'],1)

    def test_unknown(self):
        self.assertIsNone(self.run_case(receipt=None)['slots'])

    def test_censor(self):
        self.assertTrue(self.run_case(cutoff=A+9*DAY)['censored'])

    def test_gap(self):
        del self.cal[A+DAY]
        self.assertEqual(self.run_case()['status'],'incomplete')

    def test_lags(self):
        self.assertEqual([self.run_case(7,lag=i)['slots'] for i in range(4)],[3,2,1,0])
        self.assertEqual(self.run_case(7,skip=1)['submission'],stamp(A+9*DAY,10))

    def test_tail(self):
        before = self.run_case(8)
        self.cal = {k:v for k,v in self.cal.items() if k <= A+10*DAY}
        self.assertEqual(before,self.run_case(8,cutoff=A+10*DAY))
        self.assertIsNone(self.run_case(14,cutoff=A+10*DAY)['forecast'])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.run_case(-1)

    def test_repeat(self):
        a,b=io.StringIO(),io.StringIO()
        grid(a)
        grid(b)
        self.assertEqual(a.getvalue(),b.getvalue())
        self.assertEqual(len(a.getvalue().splitlines()),361)

    def test_clip(self):
        from history import summarize
        with self.assertRaises(ValueError):
            summarize([dict(rows=[['2011-01-01','JL']])])

    def test_provenance(self):
        from history import summarize
        import json
        buf = io.StringIO()
        v = dict(commit='example',committed='later',rows=[['2010-12-01','dL']])
        result = summarize([v],buf)
        rows = [json.loads(s) for s in buf.getvalue().splitlines()]
        self.assertEqual([r['censored'] for r in rows],[False,True])
        self.assertTrue(all(r['receipt'] is None and r['forecast'] is None for r in rows))
        self.assertIsNone(result['windows'][2]['expired'])

    def test_no_requests(self):
        self.cal = {d:(x,False,n) for d,(x,_,n) in self.cal.items()}
        result = self.run_case()
        self.assertEqual((result['sessions'],result['slots']),(3,0))

    def test_monotonic_knowledge(self):
        for i in range(6):
            for lag in range(4):
                slots = [self.run_case(d,i,lag=lag)['slots'] for d in range(70)]
                self.assertEqual(slots,sorted(slots,reverse=True))
