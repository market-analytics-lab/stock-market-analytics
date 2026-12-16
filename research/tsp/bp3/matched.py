"""BP3 • calendar-expanded BP2 default, USD, no post-2010 observations."""
from datetime import date, timedelta
from pathlib import Path
from decimal import Decimal
from bisect import bisect_left
from collections import defaultdict
from itertools import groupby
import csv, hashlib, json, zipfile, sys
import numpy as np
from intake import SHA, extract
from study import load, ROOT, PRICE_ONLY, C
from tsp_research.payroll import holidays, schedule, deferral, LIMITS
from plan import bounds
DAY=timedelta(days=1)
END=date(2010,12,31)
NET=.8

def need(ok,why):
    if not ok:raise ValueError(why)

def inputs(folder):
    z=folder/'ff.zip'
    need(hashlib.sha256(z.read_bytes()).hexdigest()==SHA['ff.zip'],'daily digest')
    with zipfile.ZipFile(z) as f:
        tape=extract(f.read(f.namelist()[0]).decode().splitlines(),8)
    ds=[date.fromisoformat(k) for k in tape]
    need(len(ds)==22229 and ds[-1]==END and len({d.strftime('%Y%m') for d in ds})==1008,'coverage')
    arr=np.array(list(tape.values()))
    eq=dict(zip(ds,np.cumprod(1+arr[:,0]).tolist()))
    bill=dict(zip(ds,arr[:,1].tolist()))
    pre=[d for d in ds if d.year<1947]
    renewed=max(pre,key=eq.get)
    need(renewed.year>1931,'warm-up peak conflict')
    nav,_,meta=load(folder/'spx',folder/'nav')
    parent=json.loads((ROOT/'phase6d/results.json').read_text())['coverage']
    for key in ['spx_hash','nav_hash']:
        need(meta[key]==parent[key],key)
    with (folder/'spx').open() as f:spx={date.fromisoformat(d):float(v) for d,v in csv.reader(f)}
    need(list(spx)==[d for d in ds if d>=date(1957,3,4)],'date discrepancy')
    alt=spx.copy()
    alt[date(2006,3,31)]=1294.83
    def flags(q):return {k:v[1] for k,v in months(q).items()}
    need(flags(alt)==flags(spx),'SPX conflict changes eligibility')
    prices={date.fromisoformat(d):float(v[C]) for d,v in nav.items()}
    qc=dict(days=len(ds),pre_peak=str(renewed),nav=len(prices),checks=len(meta['annual_checks']),
            aligned=len(spx),march_alternate_changed=0,ff=SHA['ff.zip'],spx=meta['spx_hash'],nav_hash=meta['nav_hash'])
    return [('TSP',2006,spx,prices),('proxy',1947,eq,eq)],bill,qc

def months(signal):
    # Keep only the final session per month. Caller supplies a complete pinned calendar.
    high=0
    out={}
    for d,x in signal.items():
        need(x>0 and d<=END,'invalid mark')
        if x>=high:high,peak=x,d
        out[d.year,d.month]=(d,10*x<=9*high,peak,1-x/high,x)
    return out

def slot(start,lag):
    closed=set().union(*(holidays(y) for y in (start.year-1,start.year,start.year+1)))
    def advance(d):
        while d.weekday()>4 or d in closed:d-=DAY
        return d
    due=advance(start-2*DAY)
    filed=advance(due-14*lag*DAY)
    return filed,due,filed.replace(day=1)-DAY

def elections(year,marks,unit,lag,arm,actual):
    cal=schedule(year)
    n=len(cal)
    need(n in (26,27) and unit in ('pct','usd') and arm in ('steady','half') and lag in (0,1,2),'grid')
    regime=year if actual else 2026
    cap,addition=LIMITS[regime]
    target=n*350+2100
    need(target<=cap and target+175*n<=min(addition,n*3500),'limit')
    grid={k:35*k for k in range(10,41)} if unit=='pct' else {k:k for k in range(350,1401)}
    tails=bounds([{k:v*100 for k,v in grid.items()}]*n,target*100,unit,1)
    used=boost=0
    rows=[]
    for i,(start,pay) in enumerate(cal,1):
        filed,due,m=slot(date.fromisoformat(start),lag)
        obs,flag,peak,*_=marks[m.year,m.month]
        need(obs<=m<filed<=due<date.fromisoformat(start)<date.fromisoformat(pay),'ordering')
        prior=boost
        if arm=='half' and flag:boost=min(1050,boost+175)
        goal=target*i if arm=='steady' else (350*i+boost)*n+1050*i
        feasible=[k for k,v in grid.items() if (target-used-v)*100 in tails[i] and used+v<=350*i+2100]
        need(feasible,'unreachable')
        k=min(feasible,key=lambda k:(abs(n*(used+grid[k])-goal),k))
        e=grid[k]
        # For dollar elections the full-match plateau equals payroll at the baseline rate.
        a=deferral(Decimal(3500),k if unit=='pct' else 10,regime,Decimal(used),Decimal(used+175*(i-1)))
        need((unit=='usd' or a['employee']==e) and not a['clipped'] and not a['missed'] and
             a['automatic']==35 and a['match']==140,'match or clipping')
        used+=e
        need(used+(n-i)*350<=cap and used+175*i<=addition,'headroom')
        rows.append(dict(year=year,check=i,observed=obs,peak=peak,filed=filed,receipt=due,period=start,
                         payday=date.fromisoformat(pay),flag=int(flag),boost=boost-prior,election=k,
                         employee=e,automatic=int(a['automatic']),match=int(a['match']),ytd=used,
                         cap_room=cap-used,future_match_floor=175*(n-i),gross_left=2100+350*i-used))
    need(used==target and rows[-1]['gross_left']==0,'target')
    return rows

def reconcile(a,b):
    need(len(a)==len(b)>0,'pair size')
    for x,y in zip(a,b):
        need(all(x[k]==y[k] for k in ('filed','payday','automatic','match','flag')),'unmatched')
    need(sum(x['employee'] for x in a)==sum(x['employee'] for x in b),'principal')

def stats(rows):
    amounts=[r['employee'] for r in rows]
    return dict(checks=len(rows),employee=sum(amounts),automatic=sum(x['automatic'] for x in rows),
                match=sum(x['match'] for x in rows),missed=0,flags=sum(x['flag'] for x in rows),
                boosts=sum(x['boost']>0 for x in rows),max_pay=max(amounts),last_pay=amounts[-1],
                last_three_extra=sum(amounts[-3:])-1050,changes=sum(a!=b for a,b in zip(amounts,amounts[1:])),
                headroom=rows[-1]['cap_room'],mid_gross_draw=2100-rows[len(rows)//2-1]['gross_left'],
                peak_net_draw=NET*(max(amounts)-350))

def value(start,rows,prices,bills,actual):
    allowed=[d for d in prices if not actual or str(d)!=PRICE_ONLY]
    due={}
    for r in rows:
        pay=r['payday']
        j=bisect_left(allowed,pay)
        need(j<len(allowed),'unposted')
        r['posted']=allowed[j]
        due[pay]=r
    shares=outside=pending=interest=worst=0.
    index=top=1.
    mark=prices[max(t for t in prices if t.year<start)]
    d=date(start,1,1)
    snapshots={}
    while d<=END:
        if d.month==d.day==1:outside+=2100
        before=outside+NET*(shares*mark+pending)
        earn=outside*NET*bills.get(d,0.)
        outside+=earn
        interest+=earn
        mark=prices.get(d,mark)
        index*=(outside+NET*(shares*mark+pending))/before
        top=max(top,index)
        worst=max(worst,1-index/top)
        if d in due:
            r=due[d]
            pending+=r['employee']+r['automatic']+r['match']
            outside-=NET*(r['employee']-350)
            need(outside>=-1e-7,'cash')
            r['net_reserve']=round(outside,2)
        if pending and d in prices and (not actual or str(d)!=PRICE_ONLY):
            shares+=pending/mark
            pending=0.
        if (d.month,d.day)==(12,31):
            snapshots[d.year]=(shares*mark+pending,outside)
        d+=DAY
    yr=2011-start
    retirement=shares*mark+pending
    total=NET*retirement+outside
    need(abs(outside-420*yr-interest)<1e-6 and not pending,'reserve or terminal')
    flows=sum(x['employee']+175 for x in rows)
    return dict(retirement=retirement,equity_gain=retirement-flows,cash=outside,interest=interest,
                household=total,max_dd_pct=100*worst,min_pay_cash=min(r['net_reserve'] for r in rows)),snapshots

def factors(series,returns=False):
    # End of day marks for independent marginal-flow valuation.
    marks={}
    v=1.
    d=min(series)
    while d<=END:
        v=v*(1+NET*series.get(d,0.)) if returns else series.get(d,v)
        marks[d]=v
        d+=DAY
    return marks

def attribution(a,b,end,eq,rf):
    stock=cash=0.
    for x,y in zip(a,b):
        w=NET*(y['employee']-x['employee'])
        post=x['posted']
        stock+=w*(eq[end]/eq[post] if post<=end else 1.)
        cash-=w*rf[end]/rf[x['payday']]
    return stock,cash

def intervals(rows,signal):
    # Outcome-only peak recovery labels, never read by the planner.
    spans=[]
    dates=list(signal)
    for r in rows:
        if not r['flag']:continue
        peak=r['peak']
        recovery=next((t for t in dates[bisect_left(dates,r['observed']):] if signal[t]>=signal[peak]),None)
        spans.append((peak,max(recovery or END,date(r['year'],12,31)),recovery is None,r['boost']>0))
    return merge(spans)

def merge(spans):
    groups=[]
    for start,stop,opened,active in sorted(spans):
        if groups and (start<=groups[-1][1]+DAY or start.year==groups[-1][1].year):
            g=groups[-1]
            g[1]=max(stop,g[1])
            g[2]|=opened
            g[3]|=active
        else:groups.append([start,stop,opened,active])
    return groups

def inference(scores):
    if len(scores)<20:return {'status':'withheld','complete':len(scores)}
    x=np.array(scores)
    rng=np.random.Generator(np.random.PCG64(20261212))
    result={'status':'conditional','complete':len(x)}
    for block in (3,6):
        roots=rng.integers(len(x),size=(9999,(len(x)+block-1)//block))
        idx=(roots[:,:,None]+np.arange(block)).reshape(9999,-1)[:,:len(x)]%len(x)
        means=x[idx].mean(axis=1)
        result[str(block)]=dict(ci=np.percentile(means,[2.5,97.5]).tolist(),mean=float(x.mean()),
                               p=float((1+sum(means-x.mean()>=x.mean()))/10000))
    return result

def environment(year,bars):
    seq=[bars[y,m] for y,m in sorted(bars) if y<=year]
    annual=seq[-1][4]/seq[-13][4]-1
    regime='rising' if annual>=.15 else 'declining' if annual<=-.15 else 'middle'
    return dict(regime=regime,correction=int(any(r[1] for r in seq[-12:])),
                prolonged=int(any(min(r[3] for r in seq[len(seq)+i-2:len(seq)+i+1])>=.2 for i in range(-12,0))),
                rapid=int(any(seq[i-1][3]>0 and seq[i][4]>=1.1*seq[i-1][4] for i in range(-12,0))))

def write(out,key,data):
    with (out/(key+'.csv')).open('x') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        for row in data:w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})

def run(folder,out):
    need(__debug__,'enable assertions')
    panels,rf,qc=inputs(folder)
    out.mkdir()
    sums,checks,years,cycles,failures=[],[],[],[],[]
    result={'admission':qc,'runs':{}}
    bills=factors(rf,True)
    for name,start,signal,prices in panels:
        actual=name=='TSP'
        equity=factors(prices)
        marks=months(signal)
        env={y:environment(y,months(prices) if not actual else marks) for y in range(start,2011)}
        for unit in ['pct','usd']:
            for lag in [0,1,2]:
                ident=dict(panel=name,grid=unit,lag=lag)
                tag=f'{name}-{unit}-{lag}'
                pairs={}
                for y in range(start,2011):
                    try:
                        a,b=[elections(y,marks,unit,lag,arm,actual) for arm in ['steady','half']]
                        reconcile(a,b)
                        pairs[y]=(a,b)
                    except (ValueError,KeyError) as e:failures.append(dict(**ident,year=y,error=str(e)))
                if len(pairs)!=2011-start:continue
                arms=[]
                for i,arm in enumerate(['steady','half']):
                    rs=[pair[i] for pair in pairs.values()]
                    allrows=sum(rs,[])
                    v,snap=value(start,allrows,prices,rf,actual)
                    checks.extend(dict(**ident,arm=arm,**r) for r in allrows)
                    metrics=stats(allrows)
                    for key in ['changes','last_three_extra','mid_gross_draw']:
                        metrics[key]=sum(stats(r)[key] for r in rs)
                    metrics['headroom']=min(stats(r)['headroom'] for r in rs)
                    arms.append(dict(**ident,arm=arm,years=len(rs),**metrics,**v,
                        mean_last=np.mean([r[-1]['employee'] for r in rs]).item(),
                        max_last=max(r[-1]['employee'] for r in rs),unmatched=0))
                net=arms[1]['household']-arms[0]['household']
                annual=[]
                for y,(a,b) in pairs.items():
                    stock,cash=attribution(a,b,END,equity,bills)
                    st,ca=attribution(a,b,date(y,12,31),equity,bills)
                    year=dict(**ident,year=y,**env[y],flags=sum(r['flag'] for r in b),
                         boosts=sum(r['boost']>0 for r in b),cohort_stock=st,cohort_interest=ca,
                         cohort=st+ca,terminal_stock=stock,terminal_interest=cash,terminal=stock+cash)
                    for label,rows in [('steady',a),('half',b)]:
                        year.update({label+'_'+k:v for k,v in stats(rows).items()})
                    annual.append(year)
                need(abs(sum(r['terminal'] for r in annual)-net)<.001,'marginal flows')
                need(abs(sum(r['terminal_interest'] for r in annual)-arms[1]['interest']+arms[0]['interest'])<.0001,'interest')
                years.extend(annual)
                groups=[]
                for low,high,cens,activated in intervals([r for _,b in pairs.values() for r in b],signal):
                    selected=[r for r in annual if low.year<=r['year']<=high.year]
                    impact=sum(r['terminal'] for r in selected)
                    groups.append(dict(**ident,peak=low,through=high,censored=int(cens),active=int(activated),
                         years=len(selected),flags=sum(r['flags'] for r in selected),terminal=impact,
                         local_sum=sum(r['cohort'] for r in selected),omit_delta=net-impact))
                cycles.extend(groups)
                support=[g['local_sum'] for g in groups if g['active'] and not g['censored']]
                impacts=sorted([g['terminal'] for g in groups],key=abs,reverse=True)
                result['runs'][tag]=dict(groups=len(groups),complete=len(support),
                    background=net-sum(impacts),top_share=abs(impacts[0])/sum(map(abs,impacts)) if any(impacts) else None,
                    omit_two=net-sum(impacts[:2]),inference=inference(support) if tag=='proxy-pct-0' else 'descriptive')
                for item in arms:
                    item.update(delta=item['household']-arms[0]['household'],
                                relative_pct=100*(item['household']/arms[0]['household']-1),
                                groups=len(groups),complete=len(support))
                sums.extend(arms)
    result['failures']=failures
    for key,data in [('aggregate',sums),('paychecks',checks),('years',years),('cycles',cycles)]:
        if data:write(out,key,data)
    (out/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(len(sums),len(checks),len(years),len(cycles),len(failures))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
