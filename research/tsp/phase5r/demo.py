"""Synthetic feasibility fixtures, no imports of historical prices or author labels."""
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from statistics import NormalDist
import json
from tsp_research.execution import Order
from tsp_research.ledger import fingerprint, simulate
from tsp_research.payroll import deferral, LIMITS

C,G='C Fund','G Fund'
WINDOWS={'dH':(('dL',8,10),('dL',22,35)), 'dL':(('JH',20,25),('JH',40,68)),
         'JH':(('JL',48,62),), 'JL':(('dH',60,68),), 'RH':(), 'RL':()}


def windows(code,anchor,known,calendar):
    """Conservative next-session opportunity after first known evening."""
    if calendar!=sorted(set(calendar)) or any(x.weekday()>4 for x in calendar):
        raise ValueError('invalid calendar')
    if known and known<anchor:
        raise ValueError('knowledge predates anchor')
    out=[]
    for target,lo,hi in WINDOWS[code]:
        a,b=[anchor+timedelta(days=i) for i in (lo,hi)]
        remaining=[s for s in calendar if known and s>known and a<=s<=b]
        if not known:
            status='unknown'
        elif known>=b:
            status='expired'
        elif not calendar or calendar[0]>a or calendar[-1]<b:
            status='censored'
        else:
            status='eligible' if remaining else 'expired'
        out.append(dict(target=target,status=status,
                        sessions=len(remaining) if status=='eligible' else 0,
                        first=str(remaining[0]) if status=='eligible' else None))
    return out


def wilson(hits,n):
    if not 0<=hits<=n or n==0:
        raise ValueError('invalid count')
    z=NormalDist().inv_cdf(.975)
    p=hits/n
    radius=z*(p*(1-p)/n+z*z/(4*n*n))**.5
    return [round((p+z*z/(2*n)+s*radius)/(1+z*z/n),5) for s in (-1,1)]


def orders(kind,lag=0,price='40',legacy=False):
    # Engine dates identify rule eras only. All prices invented.
    ds=['2009'+'-06-'+str(i) for i in range(15,20)] if legacy else [
        '2024-06-'+str(i) for i in range(10,15)]
    nav={s:{C:D(10) if i==0 else D(price),G:D(10)} for i,s in enumerate(ds)}
    opts={'BR1':('transfer',{C:100},dict(source=G,percent=50)),
          'BR2':('transfer',{C:100},dict(source=G,dollars='100')),
          'BR3':('allocate',{C:90,G:10},{})}
    cmd,w,extra=opts[kind]
    o=Order(ds[1]+'T10:00',cmd,w,known=ds[0]+'T20:00',**extra)
    result=simulate(nav,ds,1000,{C:80,G:20},orders=[o],lag=lag)
    row=result['daily'][1+lag]
    moved=(row['shares']['opening'][C]-D(80))*D(price)
    return dict(post=result['events'][0]['day'],moved=float(moved),
                weight=float((row['shares']['opening'][C]*D(price))/row['balance']))


def paycheck(rates):
    """Four checks remaining, $600 elective room. No hypothetical tax benefits."""
    cap=LIMITS[2010][0]
    used=D(cap)-600
    added=used+600
    total=match=lost=D(0)
    for rate in rates:
        row=deferral(D(2000),rate,2010,used,added)
        used+=row['employee']
        total+=row['employee']
        match+=row['match']
        lost+=row['missed']
        added+=row['employee']+row['match']+row['automatic']
    return dict(employee=int(total),match=int(match),lost=int(lost))


def journal(events):
    prev='0'*64
    stamps={}
    values=[]
    for event in events:
        stamp=datetime.fromisoformat(event['at'])
        if stamp.utcoffset() is None or (stamps and stamp<max(stamps.values())):
            raise ValueError('missing timezone or backdated')
        if event['id'] in stamps or any(i not in stamps for i in event.get('parents',[])):
            raise ValueError('duplicate or unseen input')
        prev=fingerprint([prev,event])
        stamps[event['id']]=stamp
        values.append(prev)
    return values


def fixture():
    a=date(2009,1,5)
    ds=[a+timedelta(days=i) for i in range(100) if i%7<5]
    calendar={str(d) if d else 'unknown':windows('JH',a,a+timedelta(days=d) if d else None,ds)[0]
              for d in (0,40,55,62,150)}
    # Two publication versions straddle 10%. No post-decision rewrite.
    e=[dict(id='v1',at='2009-01-05T18:00:00-05:00',value='90.01'),
       dict(id='decision',at='2009-01-05T20:00:00-05:00',parents=['v1'],call=False),
       dict(id='v2',at='2009-01-06T09:00:00-05:00',parents=['v1'],value='89.99')]
    return dict(scope='synthetic, no historical or live signals',window_by_known_day=calendar,
                interval95={str(n):wilson(n*4//5,n) for n in (10,25,100,500)},
                transfer={k:orders(k) for k in ('BR1','BR2','BR3')},
                lag_days=[orders('BR1',i)['post'] for i in range(4)],
                pay={k:paycheck(rates) for k,rates in [
                    ('front_loaded',[30,0,0,0]),('reserved',[15,5,5,5]),('spread',[7,8,7,8])]},
                journal=e,hashes=journal(e),threshold_calls=[D(x['value'])<=90 for x in (e[0],e[2])])


if __name__=='__main__':
    print(json.dumps(fixture(),indent=2,sort_keys=True))
