"""Pure closing-NAV ledger. All portfolio inputs explicit, no signal generation."""
from collections import defaultdict
from dataclasses import asdict
from datetime import date
from decimal import Decimal as D, localcontext
from hashlib import sha256
import json
from .execution import allowed, posting, weights_valid, MODERN
from .payroll import ZERO, cents

SOURCES = ('employee','automatic','match')


def encode(value):
    return json.dumps(value, default=str, sort_keys=True, separators=(',',':'))


def fingerprint(value):
    return sha256(encode(value).encode()).hexdigest()


def split(value, weights):
    return {f:D(value)*p/100 for f,p in weights.items()}


def xirr(flows):
    """ACT/365, negative deposits and one positive liquidation."""
    first = date.fromisoformat(flows[0][0])
    series = [((date.fromisoformat(d)-first).days/365,float(x)) for d,x in flows]
    if series[-1][0]<=0 or series[-1][1]<=0 or any(x>0 for _,x in series[:-1]):
        return None
    def npv(rate):
        return sum(x/(1+rate)**t for t,x in series)
    low,high = -.999999,1.
    while npv(high)>0 and high<1e6:
        high *= 2
    if npv(low)<0 or npv(high)>0:
        return None
    for _ in range(85):
        mid = (low+high)/2
        if npv(mid)>0:
            low=mid
        else:
            high=mid
    return (low+high)/2


def simulate(*args, **kwargs):
    with localcontext() as ctx:
        ctx.prec = 36
        return _simulate(*args, **kwargs)


def _simulate(data, sessions, initial, weights, pays=(), orders=(), election=None,
              lag=0, deposits_first=False, reopen=MODERN, opening_count=0,
              emit=None, restricted=False):
    if not sessions or sessions != sorted(set(sessions)) or opening_count<0:
        raise ValueError('Invalid pricing calendar')
    start, end = sessions[0], sessions[-1]
    if start<='2003-05-31' or any(date.fromisoformat(s).weekday()>4 for s in sessions):
        raise ValueError('Nonpricing day')
    if reopen<MODERN:
        raise ValueError('Invalid transition')
    session_set=set(sessions)
    initial = D(initial)
    route = weights if election is None else election
    if initial<=0 or not weights_valid(weights,start) or not weights_valid(route,start):
        raise ValueError('Invalid opening holdings')
    daily = []
    chain = '0'*64
    def log(**row):
        nonlocal chain
        chain = fingerprint([chain,row])
        row['hash']=chain
        if emit:
            emit(row)
        else:
            daily.append(row)

    pay_dates = defaultdict(list)
    posts = defaultdict(list)
    if len({p['pay'] for p in pays}) != len(pays):
        raise ValueError('Duplicate pay')
    for p in pays:
        if (not start<p['pay']<=end or min(p[k] for k in SOURCES)<0
                or sum(p[k] for k in SOURCES)!=p['flow']):
            raise ValueError('Invalid pay entry')
        pay_dates[p['pay']].append(p)
        if p['post']:
            if p['post']<p['pay'] or (p['post']<=end and p['post'] not in sessions):
                raise ValueError('Invalid posting')
            posts[p['post']].append(p)

    arrivals = defaultdict(list)
    for o in orders:
        if not start<o.at[:10]<=end:
            raise ValueError('Request outside replay')
        arrivals[o.at[:10]].append(o)
    due = defaultdict(list)
    pending = {}
    counts = defaultdict(int)
    counts[start[:7]]=opening_count
    shares = {}
    capital = initial
    unit = peak = D(1)
    max_dd = outstanding = ZERO
    events = []
    external = [(start,-initial)]
    totals = dict.fromkeys(SOURCES,ZERO)
    last = initial
    for day in sorted(set(sessions)|set(pay_dates)|set(arrivals)):
        outstanding += sum(p['flow'] for p in pay_dates[day])
        actions = []
        for o in sorted(arrivals[day],key=lambda x:x.at):
            post,status = posting(o,sessions,lag,reopen)
            group = 'future' if o.kind=='elect' else 'balance'
            if group in pending:
                post,status=None,'conflict'
            if restricted and '2008-04-01'<=day<'2008-05-01' and group=='balance':
                post,status=None,'mail-only'
            if post:
                due[post].append((group,o))
                pending[group]=post
            actions.append(dict(request=asdict(o),status=status,post=post))
        if day not in session_set or day not in data:
            if day in session_set:
                raise ValueError('Missing pricing date '+day)
            log(day=day,requests=actions,pay=pay_dates[day],receivable=outstanding)
            continue
        nav = data[day]
        def price(f):
            if f not in nav or not nav[f].is_finite() or nav[f]<=0:
                raise ValueError('Missing/invalid price '+day+' '+f)
            return nav[f]
        def values(book):
            return {f:q*price(f) for f,q in book.items()}
        def total():
            return sum((sum(values(b).values()) for b in shares.values()),ZERO)
        def units(amounts):
            return {f:v/price(f) for f,v in amounts.items() if v}
        if day==start:
            shares['opening']=units(split(initial,weights))
        pre = total()
        unit *= pre/last
        peak = max(peak,unit)
        max_dd=max(max_dd,1-unit/peak)
        for group,o in due[day]:
            del pending[group]
            if group=='future':
                route=o.weights
                actions.append(dict(election=o.at,status='effective',weights=route))
        flow = sum((p['flow'] for p in posts[day]),ZERO)
        for step in (('deposit','balance') if deposits_first else ('balance','deposit')):
            if step=='deposit':
                for p in posts[day]:
                    for source in SOURCES:
                        totals[source]+=p[source]
                        if not p[source]:
                            continue
                        book=shares.setdefault(source,{})
                        for f,q in units(split(p[source],route)).items():
                            book[f]=book.get(f,ZERO)+q
                    outstanding-=p['flow']
                    capital+=p['flow']
                if flow:
                    external.append((day,-flow))
                continue
            for group,o in due[day]:
                if group!='balance':
                    continue
                part=D(o.percent)/100
                held=sum(b.get(o.source,ZERO) for b in shares.values())
                status='posted'
                if o.kind=='transfer':
                    if not held:
                        status='insufficient'
                    elif o.dollars:
                        amount=D(o.dollars)
                        if amount<=0 or amount!=cents(amount) or o.percent!=100:
                            raise ValueError('Invalid dollar transfer')
                        part=amount/(held*price(o.source))
                        if part>1:
                            status='insufficient'
                bucket=day[:7]
                updated={}
                if status=='posted':
                    for source,b in shares.items():
                        old=values(b)
                        if o.kind=='allocate':
                            new=split(sum(old.values()),o.weights)
                        else:
                            new=old.copy()
                            sold=old.get(o.source,ZERO)*part
                            if sold:
                                new[o.source]-=sold
                                for f,v in split(sold,o.weights).items():
                                    new[f]=new.get(f,ZERO)+v
                        if old!=new and not allowed(day,counts[bucket],old,new):
                            status='restricted'
                            break
                        updated[source]=units(new)
                if status=='posted':
                    if all(abs(updated[s].get(f,ZERO)-b.get(f,ZERO))<D('1e-24')
                           for s,b in shares.items() for f in set(b)|set(updated[s])):
                        status='no-op'
                    else:
                        shares=updated
                        counts[bucket]+=1
                event=dict(requested=o.at,day=day,status=status,count=counts[bucket])
                events.append(event)
                actions.append(event)
        last=total()
        if (abs(last-pre-flow)>D('1e-16') or outstanding<0
                or any(v<0 for b in shares.values() for v in b.values())):
            raise ArithmeticError('Ledger invariant '+day)
        log(day=day,prior_mark=pre,balance=last,shares=shares,unit=unit,
            flow=flow,route=route,receivable=outstanding,requests=actions,
            pay=pay_dates[day],posted=[p['pay'] for p in posts[day]],count=counts[day[:7]])
        # Freeze snapshots for in-memory consumers before the next mutation.
        if not emit:
            daily[-1]['shares']={k:v.copy() for k,v in shares.items()}
    years=(date.fromisoformat(end)-date.fromisoformat(start)).days/365
    return dict(open=start,end=end,initial=initial,balance=cents(last),receivable=outstanding,
                contributions=capital-initial,gains=cents(last-capital),**totals,
                twr=float(unit-1),cagr=float(unit)**(1/years)-1 if years else None,
                xirr=xirr(external+[(end,last)]),drawdown=float(max_dd),
                flow_hash=fingerprint(pays),ledger_hash=chain,events=events,daily=daily)
