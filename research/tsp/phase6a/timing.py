"""C01. No prices, outcomes or historical label imputation."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import csv
import sys
from demo import WINDOWS
from tsp_research.payroll import holidays

ET = ZoneInfo("America/New_York")
DAY = timedelta(days=1)
A = date(2009, 9, 14)
RULES = [(k, *v) for k, vs in WINDOWS.items() for v in vs]
DELAYS = (0, 1, 3, 5, 7, 14, 21, 30, 55, 62, 150, 365)


def stamp(d, h):
    return datetime(d.year, d.month, d.day, h, tzinfo=ET)


def fixture():
    # Dense date -> (exchange, request access, pricing). Artificial interruption.
    result = {}
    for i in range(380):
        d = A + i*DAY
        x = d.weekday() < 5
        nav = x and d not in holidays(d.year)
        result[d] = (x, nav and i != 45, nav)
    return result


def audit(anchor, rule, confirmed, received, calendar, cutoff, skip=0, lag=0):
    """Confirmed and received must be aware instants. Return date objects in ET."""
    if rule not in RULES or min(skip, lag) < 0:
        raise ValueError('rule or delay')
    _, _, lo, hi = rule
    start, end = anchor + lo*DAY, anchor + hi*DAY
    if anchor > cutoff:
        raise ValueError('future anchor')
    out = dict(start=start, end=end, censored=end > cutoff, status='unknown',
               forecast=None, submission=None, posting=None, days=None,
               sessions=None, slots=None, total_x=None, total_nav=None)
    if end > cutoff:
        return dict(out, status='censored')
    dates = [anchor+i*DAY for i in range(hi+1)]
    if any(d not in calendar or len(calendar[d]) != 3 or
           any(type(b) is not bool for b in calendar[d]) for d in dates):
        return dict(out, status='incomplete')
    x, access, nav = [[d for d in dates if calendar[d][j]] for j in range(3)]
    out.update(total_x=sum(d >= start for d in x), total_nav=sum(d >= start for d in nav))
    if confirmed is None or received is None:
        return out
    if any(t.tzinfo is None or t.astimezone(ET).date() < anchor for t in (confirmed, received)):
        raise ValueError('invalid knowledge')
    known = max(confirmed, received)
    if known.astimezone(ET).date() > cutoff:
        return out
    f = next((stamp(d,20) for d in x if stamp(d,20) >= known), None)
    requests = [d for d in access if f and stamp(d,10) > f][skip:]
    # Each request is an alternative first order. Deduplicate attainable NAV dates.
    fills = set()
    for r in requests:
        possible = [d for d in nav if d >= r]
        if len(possible) > lag:
            fills.add(possible[lag])
    slots = sum(d >= start for d in fills)
    return dict(out, forecast=f, submission=stamp(requests[0],10) if requests else None,
                posting=min(fills, default=None), slots=slots,
                days=sum(d >= start and bool(f) and d > f.date() for d in dates),
                sessions=sum(d >= start and bool(f) and d > f.date() for d in x),
                status='expired' if not slots else 'full' if slots == out['total_nav'] else 'partial')


def grid(stream):
    cal = fixture()
    w = csv.writer(stream, lineterminator='\n')
    w.writerow('rule delay skip lag days sessions slots status'.split())
    for i, rule in enumerate(RULES, 1):
        for delay in DELAYS:
            t = stamp(A+delay*DAY, 20)
            for skip, lag in [(0,0),(0,1),(0,2),(0,3),(1,0)]:
                a = audit(A, rule, t, t, cal, max(cal), skip, lag)
                w.writerow([i,delay,skip,lag,a['days'],a['sessions'],a['slots'],a['status']])


if __name__ == '__main__':
    grid(sys.stdout)
