"""Validate one supplied vintage and optionally compare a previous one."""
import argparse
import csv
import json
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
from hashlib import sha256
from .catalog import ROOT, FUNDS, VERSION, RULES, changes, digest, exception, prices, spx, store


def check(start, end, published):
    # Include uncertainty of one full last-place unit on each side.
    tick = D('0.0001')
    lo = 100*((end-tick)/(start+tick)-1)
    hi = 100*((end+tick)/(start-tick)-1)
    return lo <= published+D('.005') and hi >= published-D('.005')


def periods(data, fund, size, cutoff):
    ends = {}
    for day, row in data.items():
        if day not in ('2003-05-31',) and day >= RULES['launch'][fund] and fund in row and day[:size] < cutoff[:size]:
            ends[day[:size]] = row[fund]
    def ordinal(key):
        return int(key) if size == 4 else int(key[:4])*12 + int(key[5:])
    pairs = {}
    for a, b in zip(ends, list(ends)[1:]):
        if ordinal(b) != ordinal(a)+1:
            raise ValueError('Missing return boundary')
        pairs[b] = ends[a], ends[b]
    return pairs


def audit(raw):
    data, trailer = prices(raw)
    first, last = min(data), max(data)
    if (first, last) != ('2003-05-31', '2026-12-11'):
        raise ValueError('Review changed coverage before updating snapshot contract')
    sessions = {s for s in spx() if first <= s <= last}
    missing = {d: exception(d) for d in sorted(sessions-data.keys())}
    extra = sorted(data.keys()-sessions-{'2003-05-31'})
    coverage, comparisons = {}, []
    with (ROOT/'phase2/checks.csv').open() as f:
        references = list(csv.DictReader(f))
    for fund in FUNDS:
        dates = [d for d in data if d != '2003-05-31' and fund in data[d] and d >= RULES['launch'][fund]]
        counts = {}
        for size, label in [(7, 'months'), (4, 'years')]:
            returns = periods(data, fund, size, last)
            counts[label] = len(returns)
            for ref in references:
                p = ref['period']
                if fund not in ref or len(p) != size:
                    continue
                a, b = returns[p]
                comparisons.append(dict(fund=fund, period=p, published=ref[fund],
                                        derived_pct=str(round(100*(b/a-1), 5)),
                                        compatible=check(a, b, D(ref[fund]))))
        coverage[fund] = dict(first=dates[0], last=dates[-1], eligible_rows=len(dates),
                              observed=sum(fund in r for r in data.values()), **counts)
    return dict(sha256=digest(raw), rows=len(data), trailer=trailer, funds=coverage,
                session_difference=missing, classification=dict(Counter(missing.values())),
                unexpected=extra, checks=comparisons, approved_for_trading=False), data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('csv', type=Path)
    parser.add_argument('private_dir', type=Path)
    parser.add_argument('--prior', type=Path)
    args = parser.parse_args()
    raw = args.csv.read_bytes()
    key = store(args.private_dir, raw)
    report, data = audit(raw)
    report['matches_reviewed_source'] = key == '140caecc508e7807722584313615f5f907f1a59e3853e26f9d6809874abdfd23'
    report['values'] = sum(map(len, data.values()))
    report['absent_cells'] = len(data)*len(FUNDS)-report['values']
    if args.prior:
        prior = args.prior.read_bytes()
        report['prior'] = store(args.private_dir, prior)
        report['delta'] = changes(prices(prior)[0], data)
    normalized = json.dumps(data, default=str, sort_keys=True).encode()
    report['normalized'] = store(args.private_dir, normalized)
    manifest = dict(sha256=key, adapter=VERSION, kind='supplied_tsp_nav',
                    owner='FRTIB (attributed)', url='https://www.tsp.gov/data/fund-price-history.csv',
                    rights='private review only', retrieval_utc=None, available_utc=None,
                    reviewed='2026-12-12', terms_url='https://catalog.data.gov/dataset/share-price-data',
                    parser_sha256=sha256(Path(__file__).with_name('catalog.py').read_bytes()
                                         + Path(__file__).read_bytes()).hexdigest(),
                    prior=report.get('prior'), rules=digest((ROOT/'phase2/rules.json').read_bytes()),
                    first=min(data), last=max(data), timezone='America/New_York',
                    precision=4, unit='USD/share', frequency='pricing day',
                    vintage='2026-12-12 receipt', approved=False)
    report['manifest'] = store(args.private_dir, json.dumps(manifest, sort_keys=True).encode())
    print(json.dumps(report, indent=2, sort_keys=True))
    if (not report['matches_reviewed_source'] or 'unexplained' in report['classification'] or report['unexpected']
            or not all(c['compatible'] for c in report['checks'])
            or report.get('delta', {}).get('revisions') or report.get('delta', {}).get('removed_dates')):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
