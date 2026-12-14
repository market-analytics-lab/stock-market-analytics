"""Offline field audit only. No forward labels or forecast dates exported."""
import csv,hashlib,sys,json
from datetime import date,datetime
from decimal import Decimal as D
from pathlib import Path
from evaluate import write,load

TAPE='46b50f8ce7378fa07d5ada59c39d3ee669fa810c1250c5e90760952de753ca0a'
CHECK='2d4daa3e8166d642ad436e0f92b9af42ebed7c4c9c21936bc7e018f3e31b14d5'

def geometry(bar):
    o,h,l,c=bar
    if not all(v.is_finite() and v>0 for v in bar) or not l<=min(o,c)<=max(o,c)<=h:
        raise ValueError('malformed bar')
    return c-o,h-max(o,c),min(o,c)-l,h-l

def sequence(context):
    if len(context)!=9:return None
    values=[geometry(b) for b in context]
    if min(v[3] for v in values)<=D('.011'):return None
    return int(all(values[k][0]*sign>0 for k,sign in [(-3,1),(-2,-1),(-1,1)]))

def clip_check(raw):
    part,sep,_=raw.partition(b'01/03/2011,')
    if not sep or hashlib.sha256(part).hexdigest()!=CHECK:raise ValueError('Cboe vintage')
    return part

def audit(raw,check,out):
    if hashlib.sha256(raw).hexdigest()!=TAPE:raise ValueError('archive')
    data=list(csv.reader(raw.decode().splitlines()))
    closes=''.join(f'{r[0]},{r[4]}\n' for r in data).encode()
    days,prices=load(closes)
    assert days==sorted(set(days))
    bars=[tuple(map(D,r[1:])) for r in data]
    start=days.index(date(1962,1,2))
    rows=[]
    for a,b in [(1957,1961),(1962,1969),(1970,1979),(1980,1989),(1990,1996),(1997,2005),(2006,2010)]:
        ix=[i for i,d in enumerate(days) if a<=d.year<=b]
        geom=[geometry(bars[i]) for i in ix]
        hits=[sequence(bars[i-8:i+1]) for i in ix if i>=start+31]
        rows.append(dict(era=f'{a}-{b}',sessions=len(ix),flat=sum(r<=D('.011') for _,_,_,r in geom),
           identical=sum(r==0 for _,_,_,r in geom),unchanged_body=sum(g==0 for g,*_ in geom),
           no_upper=sum(u==0 for _,u,_,_ in geom),no_lower=sum(l==0 for _,_,l,_ in geom),
           open_equals_last=sum(i>0 and bars[i][0]==prices[i-1] for i in ix),
           finer_than_cent=sum(any(v!=v.quantize(D('.01')) for v in bars[i]) for i in ix),
           valid_context=sum(h is not None for h in hits),mechanical=sum(h==1 for h in hits),admitted=0))
    write(out/'audit.csv',rows)
    if hashlib.sha256(check).hexdigest()!=CHECK:raise ValueError('Cboe clip')
    cf=list(csv.DictReader(check.decode().splitlines()))
    ref={datetime.strptime(r['DATE'],'%m/%d/%Y').date():D(r['SPX']) for r in cf}
    assert len(ref)==len(cf) and max(ref)<=days[-1]
    base={d:p for d,p in zip(days,prices) if d>=min(ref)}
    dif={d:abs(base[d]-ref[d]) for d in base.keys()&ref.keys()}
    stats=dict(sessions=len(days),duplicate=0,invalid=0,first=str(days[0]),last=str(days[-1]),
      max_calendar_gap=max((b-a).days for a,b in zip(days,days[1:])),first_check=str(min(ref)),
      common=len(dif),exact=sum(v==0 for v in dif.values()),within_cent=sum(v<=D('.01') for v in dif.values()),
      max_delta=str(max(dif.values())),max_day=str(max(dif,key=dif.get)),
      archive_only=sorted(map(str,base.keys()-ref.keys())),check_only=sorted(map(str,ref.keys()-base.keys())))
    (out/'quality.json').write_text(json.dumps(stats,indent=2)+'\n')
    (out/'prices').write_bytes(closes)

if __name__=='__main__':
    audit(sys.stdin.buffer.read(),clip_check(Path(sys.argv[1]).read_bytes()),Path(sys.argv[2]))
