"""Strictly dates, metadata and ex-post CPI. No portfolio or signal imports."""
from datetime import date, timedelta
from pathlib import Path
from decimal import Decimal
from hashlib import sha256
import sys, re, json, csv
from tsp_research.catalog import ROOT, REPO
from tsp_research.payroll import holidays, LIMITS

HERE=ROOT/'phase5'
END='2026-11-30'
EXTRA={'2012-10-29','2012-10-30','2018-12-05','2025-01-09'}
GOOD='04-22 04-06 03-29 04-18 04-03 03-25 04-14 03-30 04-19 04-10 04-02 04-15 04-07 03-29 04-18 04-03'.split()
def check(ok,label):
    if not ok:
        raise ValueError(label)

def calendar():
    for y,g in enumerate(GOOD,2011):
        closed={d for d in holidays(y) if d.year==y and d.month!=10 and
                not(d.month==11 and 10<=d.day<=12) and not(y==2021 and d.month==6)}
        closed.add(date.fromisoformat(f'{y}-{g}'))
        day=date(y,1,1)
        while day.year==y and str(day)<=END:
            if day.weekday()<5 and day not in closed and str(day) not in EXTRA:
                early=str(day)[5:] in ('07-03','12-24') or (day.month==11 and day.weekday()==4 and 23<=day.day<=29)
                yield str(day),early
            day+=timedelta(days=1)

def cpi():
    data=(HERE/'cpi.csv').read_bytes()
    check(sha256(data).hexdigest()=='d4ba2aa789fbf97286364fc37c0bffe7342062ead6d577045faab3174b1583b6','CPI version')
    rows=list(csv.reader(data.decode().splitlines()))[1:]
    expected=[f'{2010+(i+11)//12}-{(i+11)%12+1:02}' for i in range(192)]
    check([s for s,v in rows]==expected,'CPI continuity')
    result={k:None if v=='.' else Decimal(v) for k,v in rows}
    check([k for k,v in result.items() if v is None]==['2025-10'],'gap')
    check(all(v.is_finite() and v>0 for v in result.values() if v is not None),'level')
    return result

def run(file):
    raw=Path(file).read_bytes()
    check(sha256(raw).hexdigest()==json.loads((ROOT/'phase2/manifest.json').read_text())['sha256'],'NAV pin')
    source=(REPO/'spx-long-ohlc.js').read_bytes()
    check(sha256(source).hexdigest() in (ROOT/'phase1/snapshot.txt').read_text(),'SPX pin')
    def subset(ds):
        return [s for s in ds if '2011-01-01'<=s<=END]
    prices=subset([s.decode() for s in re.findall(rb'\["(\d{4}-\d\d-\d\d)"',source)])
    nav=subset([line.partition(b',')[0].decode() for line in raw.splitlines()])[::-1]
    expected=dict(calendar())
    check(prices==list(expected),'Exchange discrepancy '+str(set(prices)^set(expected)))
    check(nav==sorted(set(nav)) and not set(nav)-set(prices),'Extra NAV')
    gaps=sorted(set(prices)-set(nav))
    check(all(s[5:7] in ('10','11') or s in ('2022-05-27','2022-05-31') for s in gaps),'Unresolved NAV')
    with (ROOT/'phase3/limits.csv').open() as f:
        check({int(k):(int(x),int(y)) for k,x,y in list(csv.reader(f))[1:]}==LIMITS,'limit mismatch')
    index=cpi()
    windows={}
    for n in (5,10,15,20,30):
        count=max(0,192-12*n)
        v=list(index.values())
        windows[n]=dict(overlapping=count,disjoint=191//(12*n),
            endpoints_present=sum(v[i] is not None and v[i+n*12] is not None for i in range(count)),
            every_month_present=sum(None not in v[i:i+n*12+1] for i in range(count)))
    return dict(scope='Dates only. No tactical scoring.',spx=len(prices),tsp=len(nav),
        early_candidates=[s for s,e in expected.items() if e],exceptional=sorted(EXTRA),
        without_nav=gaps,price_dates_sha256=sha256('\n'.join(prices).encode()).hexdigest(),
        nav_dates_sha256=sha256('\n'.join(nav).encode()).hexdigest(),
        cpi_levels=191,missing='2025-10',windows=windows,paired_month_capacity=191)

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),indent=2))
