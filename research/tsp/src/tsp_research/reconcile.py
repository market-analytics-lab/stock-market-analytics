"""Additional government publication controls. Keep misses visible."""
import csv
import json
import sys
from decimal import Decimal as D

from .cli import ROOT, audit, periods, check
from .catalog import digest, Path


def history(file):
    raw = Path(file).read_bytes()
    if digest(raw) != json.loads((ROOT/'phase2/manifest.json').read_text())['sha256']:
        raise ValueError("Unreviewed vintage")
    report, data = audit(raw)
    if report['unexpected'] or 'unexplained' in report['classification'] or not all(
            row['compatible'] for row in report['checks']):
        raise ValueError("Intake failure")
    return data


def checks(data):
    for path in ['phase3/references.csv', 'phase2/checks.csv']:
        with (ROOT/path).open() as f:
            for ref in csv.DictReader(f):
                period = ref.pop('period')
                source = ref.pop('source', 'Phase2')
                for fund, value in ref.items():
                    if value:
                        a, b = periods(data, fund, len(period), max(data))[period]
                        calc = (b/a-1)*100
                        yield (period, fund, value, round(calc, 6), round(calc-D(value), 6),
                               check(a, b, D(value)), source)


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('period fund reference_pct derived_pct delta_pp compatible source'.split())
    out.writerows(checks(history(sys.argv[1])))
