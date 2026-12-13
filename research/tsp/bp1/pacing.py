"""Synthetic FERS deductions. Integer cents except Decimal payroll adapter."""
from datetime import date,timedelta
from pathlib import Path
import csv,sys
from tsp_research.payroll import deferral,schedule,holidays,LIMITS,D,cents

CAP,ADD=[v*100 for v in LIMITS[2026]]
CLOSED=set.union(*(holidays(y) for y in (2025,2026)))
CASES={'early':dict(flags=(1,)),'late':dict(flags=(11,)),'expired':dict(flags=(12,)),
       'multi':{},'delay1':dict(delay=1),'delay2':dict(delay=2),'paired':dict(pair=True),
       'year27':dict(count=27),'raise':dict(raise_pay=True),'small':dict(extra=350),
       'cash':dict(cash=350),'grid':dict(extra=2101),'limit':dict(extra=15400),
       **{f'fixed{i}':dict(extra=15400,fixed=i) for i in [14,16,18]}}

def previous(d):
    while d.weekday()>4 or d in CLOSED:d-=timedelta(days=1)
    return d

def clock(period,delay):
    receipt=previous(date.fromisoformat(period)-timedelta(days=2))
    file=previous(receipt-timedelta(days=14*delay))
    return file,receipt,file.replace(day=1)-timedelta(days=1)

def pay(b,k,used=0,added=0):
    a=deferral(D(b)/100,k,2026,D(used)/100,D(added)/100)
    return tuple(int(a[key]*100) for key in ['employee','automatic','match','missed','clipped'])

def dollars(v):
    return f'{D(v)/100:.2f}'

def reachable(options,target):
    # Residual beyond mandatory floor, per election block.
    sets=[None]*(len(options)+1)
    sets[-1]={0}
    for j in reversed(range(len(options))):
        sets[j]={a+b for a in options[j].values() for b in sets[j+1] if a+b<=target}
    return sets

def simulate(case,policy,flags=(2,5,8),delay=0,count=26,raise_pay=False,
             extra=2100,cash=None,fixed=0,pair=False,eligible=True,base=10):
    if eligible is not True or base!=10 or delay not in (0,1,2) or count not in (26,27):
        raise ValueError('unregistered eligibility, baseline or calendar')
    cal=schedule(2026,'2026-01-02' if count==27 else '2026-01-09')
    assert len(cal)==count
    basic=[385000 if raise_pay and i>=13 else 350000 for i in range(count)]
    grid=[{k:pay(b,k) for k in range(5,41)} for b in basic]
    for b,g in zip(basic,grid):
        minimum=next(k for k in g if g[k][0]>=(b+19)//20 and not g[k][3])
        assert minimum<=base
    floor=[g[base][0] for g in grid]
    employer=sum(g[base][1]+g[base][2] for g in grid)
    room=min(CAP,ADD-employer,sum(basic)-employer)
    budget=sum(floor)+100*extra
    reserve=100*(extra if cash is None else cash)
    size=2 if pair else 1
    blocks=[range(j,min(j+size,count)) for j in range(0,count,size)]
    opts=[]
    for block in blocks:
        allowed={}
        for k in range(base,41):
            if all((i>=fixed or k==40) and not grid[i][k][3] and
                   grid[i][k][0]<=basic[i]*4//10 for i in block):
                allowed[k]=sum(grid[i][k][0]-floor[i] for i in block)
        opts.append(allowed)
    remain=budget-sum(floor)
    sets=reachable(opts,remain)
    reason='ok'
    if budget>room:reason='capacity'
    elif remain>reserve:reason='cash'
    elif remain not in sets[0]:reason='locked' if fixed else 'grid'
    additional=policy not in ('BP1','steady')
    if additional:reason='savings'
    rows=[]
    ytd=added=spent=hits=wanted=boosts=0
    due=''
    for j,block in enumerate(blocks):
        file,receipt,month=clock(cal[block.start][0],delay)
        active=month.year==2026 and month.month in flags
        if additional:
            i=block.start+1
            k={'flat':10,'once':10+5*(i==6),'persist':10+5*(i>=6),
               'stairs':10+5*min(6,(i-1)//2)}[policy]
        elif reason!='ok':
            k=40 if block.start<fixed else base
        else:
            feasible=[v for v,a in opts[j].items() if remain-a in sets[j+1]]
            if policy=='steady':
                def key(v):
                    new=ytd+sum(grid[i][v][0] for i in block)
                    return abs(new*count-budget*block.stop),v
            else:
                prefer=15 if active and len(block)==1 else base
                def key(v):return abs(v-prefer),v
            k=min(feasible,key=key)
            remain-=opts[j][k]
        for i in block:
            period,day=cal[i]
            e,a,m,l,c=pay(basic[i],k,ytd,added)
            ytd+=e
            added+=e+a+m
            spent+=max(0,e-floor[i])
            if ytd==CAP and not due:due=day
            wanted+=int(active)
            hits+=int(active and k==15 and e==grid[i][15][0] and i>=fixed and len(block)==1)
            boosts+=int(k>base and e>floor[i])
            rows.append(dict(case=case,policy=policy,check=i+1,file=file,receipt=receipt,
                period=period,payday=day,asof=month,flag=int(active),locked=int(i<fixed or i!=block.start),
                elected_pct=k,actual_pct=round(100*e/basic[i],5),basic=basic[i],employee=e,auto=a,
                match=m,missed=l,clipped=c,ytd=ytd,remaining=CAP-ytd,cash=max(0,reserve-spent),unfunded=max(0,spent-reserve)))
    def total(key):return sum(r[key] for r in rows)
    violations=int(ytd>CAP or added>min(ADD,sum(basic)))
    if spent>reserve:assert reason=='locked'
    assert not violations
    ok=reason=='ok' and ytd==budget and total('missed')==0 and not total('clipped')
    if reason=='ok':assert ok and remain==0
    summary=dict(case=case,policy=policy,status=reason,matched=ok,checks=count,flag_checks=wanted,
        exact_flag15=hits,above_base=boosts,cap_date=due,violations=violations,employee=ytd,auto=total('auto'),
        available=total('match')+total('missed'),match=total('match'),missed=total('missed'),
        headroom=CAP-ytd,add_room=min(ADD,sum(basic))-added,budget=budget,unused=budget-ytd,
        extra_net=ytd-sum(floor),cash_needed=spent,cash_left=max(0,reserve-spent),unfunded=max(0,spent-reserve),clipped=total('clipped'),
        gains=0,opportunity_cost=0,tracked=added+max(0,reserve-spent))
    for r in [summary]+rows:
        for key in list(r)[list(r).index('employee' if r is summary else 'basic'):]:r[key]=dollars(r[key])
    return summary,rows

def run(out):
    a,b=[],[]
    for name,params in CASES.items():
        for policy in ('BP1','steady'):
            s,t=simulate(name,policy,**params)
            a.append(s);b.extend(t)
        assert a[-1]['matched']==a[-2]['matched']
    for policy in ('flat','once','persist','stairs'):
        s,t=simulate('additional',policy,extra=15400,cash=16800,flags=())
        a.append(s);b.extend(t)
    for name,data in [('scenarios',a),('checks',b)]:
        with (out/(name+'.csv')).open('x') as f:
            w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
            w.writeheader();w.writerows(data)

if __name__=='__main__':run(Path(sys.argv[1]))
