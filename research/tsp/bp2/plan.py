"""Closed BP2 panel, monetary arithmetic in cents."""
from pacing import CASES,pay,CAP,ADD,clock,schedule,dollars,reachable
from statistics import pstdev
import sys,csv
from pathlib import Path
PANEL={**CASES,'none':dict(flags=())}
ARMS=('steady','BP1','half')

def bounds(opts,target,unit,size):
    if unit=='pct':
        return reachable([{k:v for k,v in o.items()} for o in opts],target)
    # Dollar blocks have consecutive dollar choices and constant length.
    out=[range(1)]
    for o in reversed(opts):
        r=out[-1]
        out.append(range(r.start+min(o.values()),r[-1]+max(o.values())+1,100*size))
    return out[::-1]

def solve(name,unit,arm):
    cfg=PANEL[name]
    n=cfg.get('count',26)
    cal=schedule(2026,'2026-01-02' if n==27 else '2026-01-09')
    b=[385000 if cfg.get('raise_pay') and i>=13 else 350000 for i in range(n)]
    base=[v//10 for v in b]
    extra=100*cfg.get('extra',2100)
    target=sum(base)+extra
    cash=cfg.get('cash',extra//100)*100
    fixed=cfg.get('fixed',0)
    size=2 if cfg.get('pair') else 1
    blocks=[range(i,i+size) for i in range(0,n,size)]
    assert n%size==0 and len(cal)==n
    flex=sum(base)+3*sum(base[:fixed])>target
    floor=5 if flex else 10
    def amount(i,k):return k*b[i]//100 if unit=='pct' else 100*k
    def election(i,p):return p if unit=='pct' else b[i]*p//10000
    opts=[]
    for h in blocks:
        i=h.start
        assert b[i]==b[h.stop-1]
        lo=floor if i>=fixed else 40
        grid=range(lo,41) if unit=='pct' else range((lo*b[i]+9999)//10000,election(i,40)+1)
        opts.append({k:size*amount(i,k) for k in grid})
    tail=bounds(opts,target,unit,size)
    grid_ok=target in tail[0]
    gap=max(0,3*sum(base[:fixed])-cash,extra-cash)
    # Only committed high prefixes can force floor relaxation in this registry.
    assert not flex or fixed
    status='ok'
    if target>min(CAP,min(ADD,sum(b))-sum(b)//20):status='capacity'
    elif not grid_ok:status='locked' if fixed else 'grid'
    elif gap:status='cash'
    rows=[]
    used=added=boost=0
    for j,h in enumerate(blocks):
        i=h.start
        file,receipt,month=clock(cal[i][0],cfg.get('delay',0))
        active=month.year==2026 and month.month in cfg.get('flags',(2,5,8))
        ask=active and size==1 and i>=fixed
        if ask:boost=min(extra//2,boost+b[i]//20)
        if status!='ok':k=election(i,40 if i<fixed else 10)
        else:
            limit=sum(base[:h.stop])+cash
            choices=[k for k,a in opts[j].items() if target-used-a in tail[j+1] and used+a<=limit]
            if arm=='steady':goal=2*(target*h.stop-used*n)
            elif arm=='BP1':goal=2*n*size*(b[i]*(15 if ask else 10)//100)
            else:goal=2*n*(sum(base[:h.stop])+boost-used)+extra*h.stop
            k=min(choices,key=lambda k:(abs(2*n*opts[j][k]-goal),k))
        for t in h:
            req=amount(t,k)
            if unit=='pct':e,a,m,l,c=pay(b[t],k,used,added)
            else:
                e=min(req,CAP-used)
                _,a,m,l,_=pay(b[t],10)
                assert e>=b[t]//20 or status!='ok'
                m=min(e,b[t]*3//100)+(max(0,min(e,b[t]//20)-b[t]*3//100)+1)//2
                l=b[t]//25-m
                c=req-e
            used+=e
            added+=e+a+m
            draw=used-sum(base[:t+1])
            rows.append(dict(case=name,unit=unit,policy=arm,status=status,check=t+1,file_slot=file,
              receipt_slot=receipt,period=cal[t][0],payday=cal[t][1],flag=int(active),locked=int(t<fixed or t!=i),
              election=k,rate_pct=round(100*e/b[t],6),basic=b[t],employee=e,automatic=a,match=m,missed=l,
              clipped=c,ytd=used,headroom=CAP-used,future_match_floor=sum(b[t+1:])//20,
              extra=e-base[t],draw=draw,balance=cash-draw,prefix_gap=max(0,draw-cash)))
    def total(key):return sum(r[key] for r in rows)
    x=[r['employee'] for r in rows]
    p=[r['rate_pct'] for r in rows]
    assert used<=CAP and added<=min(ADD,sum(b))
    if status=='ok':assert used==target and not total('clipped')+total('missed') and min(r['balance'] for r in rows)>=0
    s=dict(case=name,unit=unit,policy=arm,status=status,checks=n,floor_pct=floor,grid_possible=grid_ok,
        changes=sum(a['election']!=z['election'] for a,z in zip(rows,rows[1:])),
        max_pct=max(p),last_pct=p[-1],sd_pct=round(pstdev(p),4),jump_pp=round(max(abs(u-v) for u,v in zip(p,p[1:])),4),
        mean_check=round(sum((i+1)*v for i,v in enumerate(x))/used,4),target=target,employee=used,
        shortfall=target-used,automatic=total('automatic'),available=sum(b)//25,match=total('match'),missed=total('missed'),
        headroom=CAP-used,clipped=total('clipped'),peak=max(x),last=x[-1],sd=round(pstdev(x)),
        late_extra=sum(max(0,r['extra']) for r in rows[-3:]),mid_extra=rows[n//2-1]['draw'],reserve=cash,
        target_cash_gap=gap,peak_draw=max(r['draw'] for r in rows),fallback_or_plan_gap=max(r['prefix_gap'] for r in rows))
    for r in [s]+rows:
        for key in list(r)[list(r).index('target' if r is s else 'basic'):]:r[key]=dollars(r[key])
    return s,rows

def run(out):
    sums=[];checks=[]
    for name in PANEL:
        for unit in ('pct','usd'):
            for arm in ARMS:
                s,r=solve(name,unit,arm)
                sums.append(s);checks.extend(r)
    for key,data in [('scenarios',sums),('paychecks',checks)]:
        with (out/(key+'.csv')).open('x') as f:
            w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
            w.writeheader();w.writerows(data)
if __name__=='__main__':run(Path(sys.argv[1]))
