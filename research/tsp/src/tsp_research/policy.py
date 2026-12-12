"""Phase 4 v1. No account, market archive or future price access in decide()."""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal as D
from .execution import ET
from .passive import C, G

WEEKS = {'P1':39, 'P1-35':35, 'P1-43':43}
RUNGS = {'P2':(10,20), 'P2-8':(8,18), 'P2-12':(12,22)}
ROUTING = {'P3':10, 'P3-8':8, 'P3-12':12}
ARMS = ('B10', *WEEKS, *RUNGS, *ROUTING, 'calendar', 'C-flow')


def mix(p):
    return {k:v for k,v in [(C,p),(G,100-p)] if v}


@dataclass(frozen=True)
class Frame:
    day: str
    close: D | None
    high: D | None
    weekly: bool
    monthly: bool
    weeks: tuple
    months: tuple

    def trend(self, n, weekly):
        xs = (self.weeks if weekly else self.months)[-n:]
        if len(xs)!=n or None in xs or self.close is None:
            return None
        return self.close*n-sum(xs)


def frames(calendar, releases, end):
    """Calendar includes a successor session, never use next observed bar as calendar.
    Each vintage is (session, aware availability, decimal close). Missing history
    disables the running high until repaired. Revisions affect later decisions only.
    """
    if not calendar or calendar != sorted(set(calendar)) or calendar[-1]<=end:
        raise ValueError('Need distinct scheduled sessions and a successor')
    dates = {s:date.fromisoformat(s) for s in calendar}
    if any(d.weekday()>4 for d in dates.values()):
        raise ValueError('Weekend')
    updates = []
    for s, stamp, value in releases:
        if s>end or stamp is None:
            continue
        if stamp.utcoffset() is None or s not in dates or stamp.astimezone(ET).date()<dates[s]:
            raise ValueError('Bad release metadata')
        updates.append((stamp,s,value))
    updates.sort(key=lambda x:x[:2])
    index=0
    prices,seen={},{}
    high=None
    weeks,months=[],[]
    for i,(s,t) in enumerate(zip(calendar,calendar[1:])):
        if s>end:
            break
        cutoff=datetime.combine(dates[s],datetime.min.time(),ET).replace(hour=20)
        while index<len(updates) and updates[index][0]<=cutoff:
            stamp,k,v=updates[index]
            index+=1
            if k>s:
                raise ValueError('Future observation')
            v=D(v)
            if not v.is_finite() or v<=0 or (k in seen and seen[k]==stamp and prices[k]!=v):
                raise ValueError('Invalid or conflicting vintage')
            revised=k in prices
            prices[k],seen[k]=v,stamp
            high=max(prices.values()) if revised else max(high or v,v)
        w=dates[s].isocalendar()[:2]!=dates[t].isocalendar()[:2]
        m=s[:7]!=t[:7]
        if w:
            weeks.append(s)
        if m:
            months.append(s)
        yield Frame(s,prices.get(s),high if len(prices)==i+1 else None,w,m,
                    tuple(map(prices.get,weeks[-43:])),tuple(map(prices.get,months[-10:])))


@dataclass
class State:
    regime: int = -1
    reset_year: str = ''
    retry: int = -1
    episode: str = ''
    rung: int = 0
    reset_due: bool = False
    calendar_target: int = 80


def decide(arm, s, f, weight, route):
    """Return (balance, election, reason). weight is last visible C in percent."""
    if arm not in ARMS or not 0<=weight<=100:
        raise ValueError('Unknown policy or invalid holding')
    def action(p=None,q=None,why='decision'):
        if p is not None and abs(weight-p)<D('1e-22'):
            p=None
        return p, None if route==q else q, why
    gap=(None,None,'abstain')
    idle=(None,None,'idle')
    month=int(f.day[5:7])
    if arm=='C-flow':
        return idle
    if arm in WEEKS:
        if not f.weekly:
            return idle
        diff=f.trend(WEEKS[arm],True)
        if diff is None:
            return gap
        p=40 if diff<0 else 100
        january=month==1 and s.reset_year!=f.day[:4]
        if january:
            s.reset_year=f.day[:4]
        change=p!=s.regime or january or s.retry==p
        s.regime=p
        s.retry=-1
        return action(p,why='weekly') if change else idle
    if arm in RUNGS:
        if f.close is None or f.high is None:
            return gap
        low,high=RUNGS[arm]
        depth=(f.high-f.close)*100
        if depth>=low*f.high:
            if not s.episode:
                s.episode=f.day
                s.rung=0
                s.reset_due=False
            p=100 if depth>=high*f.high else 90
            if s.rung>=p:
                return idle
            if weight>=p-D('1e-22'):
                s.rung=p
                return action(why='satisfied')
            return action(p,why='deploy')
        if f.close==f.high and s.episode:
            s.episode=''
            s.rung=0
            s.reset_due=True
        if f.monthly and month==12 and not s.episode:
            s.reset_due=True
        if s.reset_due:
            ans=action(80,why='reset')
            if ans[0] is None:
                s.reset_due=False
            return ans
        return idle
    if not f.monthly:
        return idle
    if arm=='calendar':
        if month in (6,9,12):
            s.calendar_target={6:90,9:100,12:80}[month]
        elif s.retry<0:
            return idle
        s.retry=-1
        return action(s.calendar_target,why='calendar')
    if arm=='B10':
        diff=f.trend(10,False)
        if diff is None:
            return gap
        p=100 if diff>0 else 0
        # Only transitions or live retries may move the old book. The election
        # may need a separate retry if its processing date was different.
        move=p!=s.regime or p==s.retry
        s.regime=p
        s.retry=-1
        return action(p if move else None,p,'monthly')
    if f.close is None or f.high is None:
        return gap
    return action(q=100 if (f.high-f.close)*100>=ROUTING[arm]*f.high else 80,
                  why='route')


def outcome(s,reason,p,success,episode):
    if reason=='deploy':
        if success and s.episode==episode:
            s.rung=max(s.rung,p)
    elif reason=='reset':
        if success and not s.episode:
            s.reset_due=False
    elif reason in ('weekly','calendar','monthly'):
        s.retry=-1 if success else p
