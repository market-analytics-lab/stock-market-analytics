"""Offline, private-by-default source adapters. No strategy inputs released."""
import csv
import io
import json
import re
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parents[1]
RULES = json.loads((ROOT / 'phase2/rules.json').read_text())
VERSION = 'tsp-wide-v1'
FUNDS = list(RULES['launch'])


def digest(raw):
    return sha256(raw).hexdigest()


def store(directory, raw):
    directory = directory.resolve()
    if directory.is_relative_to(REPO):
        raise ValueError('Private directory must be outside checkout')
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / digest(raw)
    if not path.exists():
        with path.open('xb') as out:
            out.write(raw)
        path.chmod(0o400)
    if path.is_symlink() or path.read_bytes() != raw:
        raise ValueError('Snapshot integrity failure')
    return path.name


def prices(raw, funds=FUNDS):
    rows = csv.reader(io.StringIO(raw.decode('utf-8-sig')), strict=True)
    header = next(rows, [])
    if header[:1] != ['Date'] or sorted(header[1:]) != sorted(funds):
        raise ValueError('Unexpected schema')
    result, trailer = {}, False
    previous = None
    for row in rows:
        if len(row) != len(header) or trailer:
            raise ValueError('Bad width or interior empty row')
        if not any(row):
            trailer = True
            continue
        day = row[0]
        if date.fromisoformat(day).isoformat() != day or (previous and day >= previous):
            raise ValueError('Date format, duplicate or non-descending date')
        previous = day
        result[day] = {}
        for fund, text in zip(header[1:], row[1:]):
            seed = fund in RULES['valuation_only'].get(day, [])
            if day < RULES['launch'][fund] and not seed:
                if text:
                    raise ValueError('Unexpected pre-launch observation')
                continue
            if not re.fullmatch(r'[0-9]+\.[0-9]{4}', text) or Decimal(text) <= 0:
                raise ValueError('Missing or invalid NAV or precision')
            result[day][fund] = Decimal(text)
    if not result:
        raise ValueError('No observations')
    return dict(sorted(result.items())), trailer


def changes(old, new):
    keys = old.keys() & new.keys()
    return {'removed_dates': sorted(old.keys()-new.keys()),
            'added_dates': sorted(new.keys()-old.keys()),
            'revisions': [(d, f) for d in sorted(keys) for f in FUNDS
                          if old[d].get(f) != new[d].get(f)]}


def spx():
    raw = (REPO / 'spx-long-ohlc.js').read_bytes()
    if digest(raw) != '6fc6025547d21454d3c675dd0a693300f755ca462785cd9f4c08b354c20f021e':
        raise ValueError('SPX revision requires calendar review')
    body = raw.decode().split('window.SPX_LONG_OHLC = ', 1)[1].strip().removesuffix(';')
    return {r[0] for r in json.loads(body)['daily']}


def exception(day):
    d = date.fromisoformat(day)
    if d.month == 10 and d.weekday() == 0 and 8 <= d.day <= 14:
        return 'October holiday candidate'
    if d.month == 11 and (d.day == 11 or (d.day == 12 and d.weekday() == 0)):
        return 'November holiday candidate'
    return RULES['exceptions'].get(day, 'unexplained')


def asof(records, cutoff):
    """Aware datetime inputs. No inferred timestamp for unknown releases."""
    if cutoff.utcoffset() is None:
        raise ValueError('timezone required')
    eligible = [r for r in records if r['available'] is not None
                and r['available'] <= cutoff and r['observed'] <= cutoff]
    return max(eligible, key=lambda r: (r['observed'], r['available'], r['revision']),
               default=None)
