"""Illustrative, fully eligible civilian FERS. All money is Decimal USD."""
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_HALF_UP
from bisect import bisect_left

# Consecutive tax years starting in 2006. See phase3/EVIDENCE.md.
LIMITS = dict(enumerate(zip(
    [15000,15500,15500,16500,16500,16500,17000,17500,17500,18000,18000,
     18000,18500,19000,19500,19500,20500,22500,23000,23500,24500],
    [44000,45000,46000,49000,49000,49000,50000,51000,52000,53000,53000,
     54000,55000,56000,57000,58000,61000,66000,69000,70000,72000]), 2006))
DAY = timedelta(days=1)
ZERO = D(0)


def cents(value):
    return D(value).quantize(D('.01'), rounding=ROUND_HALF_UP)


def holidays(year):
    # Standard Monday-Friday federal pay calendar assumption.
    days = set()
    for month, day in [(1,1),(7,4),(11,11),(12,25)] + ([(6,19)] if year >= 2021 else []):
        d = date(year, month, day)
        days.add(d + DAY*{5:-1, 6:1}.get(d.weekday(), 0))
    for month, dow, nth in [(1,0,3),(2,0,3),(9,0,1),(10,0,2),(11,3,4)]:
        d = date(year, month, 1)
        days.add(d+DAY*((dow-d.weekday())%7+7*(nth-1)))
    d = date(year,5,31)
    days.add(d-DAY*d.weekday())
    return days


def schedule(year, anchor='2011-01-07'):
    """Pairs of illustrative period start and adjusted pay date."""
    start = date(year,1,1)
    d = start + DAY*((date.fromisoformat(anchor)-start).days % 14)
    closed = holidays(year) | holidays(year+1)
    pairs = []
    while d <= date(year+1,1,4):
        pay = d
        while pay.weekday() >= 5 or pay in closed:
            pay -= DAY
        if pay.year == year:
            pairs.append(((d-19*DAY).isoformat(), pay.isoformat()))
        d += 14*DAY
    return pairs


def deferral(basic, rate, year, used=ZERO, additions=ZERO, eligible=True):
    cap, annual = LIMITS[year]
    if (type(rate) is not int or not 0 <= rate <= 100 or basic <= 0
            or not 0 <= used <= cap or not used <= additions <= annual):
        raise ValueError('Invalid pay, rate or opening totals')
    auto = cents(basic/100) if eligible else ZERO

    def match(value):
        first = min(value, basic*D('.03'))
        return cents(first+(min(value,basic*D('.05'))-first)/2) if eligible else ZERO

    requested = cents(basic*rate/100)
    employee = min(requested,D(cap)-used)
    # A collision needs historical adjudication, never reduce employer dollars.
    if employee + auto + match(employee) > annual-additions:
        raise ValueError('415(c) conflict requires adjudication')
    return dict(employee=employee, automatic=auto, match=match(employee),
                missed=match(basic)-match(employee), clipped=requested-employee)


def payroll(start, end, sessions, salary, rate=10, growth='0', anchor='2011-01-07',
            changes=(), receipt_lag=0, delay=0, calendar=None, prior=None,
            eligible=True, outside='0', reopen='2022-06-01'):
    """Changes are (agency receipt date, new whole percent). Endpoints are ISO dates.
    External funds replace the incremental deduction in disposable income only.
    """
    if reopen<'2022-06-01':
        raise ValueError('Unsupported transition')
    if min(delay,receipt_lag) < 0 or D(salary)<=0 or D(growth)<=-1 or D(outside)<0:
        raise ValueError('invalid assumptions')
    if start[5:]!='01-01' and prior is None:
        raise ValueError('Provide opening YTD for a midyear start')
    if (list(changes) != sorted(changes) or len({d for d,_ in changes})!=len(changes)
            or not 0<=rate<=100 or type(rate) is not int):
        raise ValueError('Ambiguous payroll instructions')
    for received, pct in changes:
        date.fromisoformat(received)
        if type(pct) is not int or not 0 <= pct <= 100:
            raise ValueError('invalid payroll election')
    usable = [s for s in sessions if not '2022-05-26' <= s < reopen]
    reserve = D(outside)
    result = []
    begin = int(start[:4])
    for year in range(begin,int(end[:4])+1):
        used, added = map(D, prior if prior and year == begin else (0,0))
        annual = cents(D(salary)*(1+D(growth))**(year-begin))
        pairs = schedule(year,anchor) if calendar is None else calendar[year]
        if not pairs or pairs != sorted(pairs) or len(set(p for _,p in pairs)) != len(pairs):
            raise ValueError('Invalid annual calendar')
        amount, remainder = divmod(int(annual*100),len(pairs))
        for i,(period,pay) in enumerate(pairs):
            if date.fromisoformat(pay).year != year or date.fromisoformat(period)>=date.fromisoformat(pay):
                raise ValueError('pay calendar mismatch')
            if not start<=pay<=end:
                continue
            basic = D(amount+(i<remainder))/100
            received, actual = max(((d,p) for d,p in changes if
                                    date.fromisoformat(d)+14*receipt_lag*DAY<date.fromisoformat(period)),
                                   default=(None,rate))
            amounts = deferral(basic,actual,year,used,added,eligible)
            used += amounts['employee']
            flow = sum(amounts[k] for k in ('employee','automatic','match'))
            added += flow
            if flow > basic or added > annual:
                raise ValueError('Compensation constraint requires review')
            topup = min(reserve,max(ZERO,amounts['employee']-cents(basic*rate/100)))
            reserve -= topup
            index = bisect_left(usable,pay)+delay
            post = usable[index] if index < len(usable) else None
            result.append(dict(pay=pay, period=period, post=post, received=received, pct=actual,
                               basic=basic, flow=flow, ytd=used, additions=added, **amounts,
                               reserve_used=topup, outside_remaining=reserve))
    return result
