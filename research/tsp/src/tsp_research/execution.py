"""Schedule online instructions without exposing future prices."""
from bisect import bisect_left
from datetime import datetime
from dataclasses import dataclass
from zoneinfo import ZoneInfo
from .catalog import RULES

ET = ZoneInfo('America/New_York')
MODERN = '2022-06-01'
G = 'G Fund'


@dataclass(frozen=True)
class Order:
    at: str                       # ISO local Eastern, minute precision
    kind: str                     # allocate, elect or transfer
    weights: dict
    source: str = ''
    percent: int = 100
    dollars: str = ''
    known: str = ''               # local information timestamp, if signal-driven


def weights_valid(weights, day):
    return (all(type(p) is int and 0 < p <= 100 and f in RULES['launch']
                and RULES['launch'][f] <= day for f,p in weights.items())
            and sum(weights.values()) == 100)


def posting(order, sessions, lag=0, reopen=MODERN):
    stamp = datetime.strptime(order.at,'%Y-%m-%dT%H:%M').replace(tzinfo=ET)
    day = stamp.date().isoformat()
    if order.at != stamp.strftime('%Y-%m-%dT%H:%M') or day<'2006-01-01' or lag<0:
        raise ValueError('Unsupported timing')
    if order.known and datetime.strptime(order.known,'%Y-%m-%dT%H:%M').replace(tzinfo=ET)>stamp:
        raise ValueError('Future information')
    if order.kind not in ('elect','allocate','transfer') or not weights_valid(order.weights,day):
        raise ValueError('Invalid instruction')
    if order.kind == 'transfer' and (day<MODERN or order.source in order.weights
            or order.source not in RULES['launch'] or RULES['launch'][order.source]>day
            or type(order.percent) is not int or not 0<order.percent<=100):
        raise ValueError('Invalid or historically unsupported transfer')
    if '2022-05-26' <= day < reopen:
        return None, 'blackout'
    idx = bisect_left(sessions,day)
    clock = stamp.hour*60+stamp.minute
    late = clock>720 or (clock==720 and day>='2010-11-05')
    if order.kind=='elect' and day>=MODERN:
        idx += 1  # nonbusiness submission assumed processed next session
    elif idx<len(sessions) and sessions[idx]==day and late:
        idx += 1
    idx += lag
    if idx>=len(sessions):
        return None,'pending'
    if '2022-05-26' <= sessions[idx] < reopen:
        return None,'blackout-review'
    return sessions[idx], 'scheduled'


def allowed(day, count, before, after):
    if day<'2008-05-01' or count<2:
        return True
    return (after.get(G,0)>before.get(G,0)
            and all(v<=before.get(f,0) for f,v in after.items() if f!=G))


def observable(records, stamp):
    """Immutable, explicitly timestamped features for future policy adapters.
    Input tuples: (identifier, observed, available, revision, numeric string).
    No chart label, queued posting, future calendar or unfiltered book returned.
    """
    from decimal import Decimal
    from types import MappingProxyType
    if stamp.utcoffset() is None:
        raise ValueError('Timezone required')
    chosen = {}
    for key, observed, available, rev, raw in records:
        if available is None or available>stamp or observed>stamp:
            continue
        if available<observed or not Decimal(raw).is_finite():
            raise ValueError('Invalid observation')
        rank = observed,available,rev
        if key not in chosen or rank>chosen[key][0]:
            chosen[key]=(rank,Decimal(raw))
        elif rank==chosen[key][0] and Decimal(raw)!=chosen[key][1]:
            raise ValueError('Conflicting vintage')
    return MappingProxyType({k:v[1] for k,v in chosen.items()})
