"""Independent first-query check. Full cost matrix, calendar reconstruction, hand eligibility."""
import csv,math,sys
from datetime import date,timedelta
from pathlib import Path
from evaluate import load
from swings import detect

def matrix(x,y):
    costs={(0,0):0}
    for i,u in enumerate(x,1):
        for j,v in enumerate(y,1):
            if abs(i-j)<=5:
                costs[i,j]=(u-v)**2+min(costs.get(z,math.inf) for z in
                                         ((i,j-1),(i-1,j),(i-1,j-1)))
    return math.sqrt(costs[len(x),len(y)])

def audit(out,raw):
    days,prices=load(raw)
    ev=detect(days,prices)
    rows=[r for r in csv.DictReader((out/'events.csv').open()) if r['status']=='scored']
    if not rows:
        print('unavailable')
        return
    r=rows[0]
    i=int(r['id'])
    t=ev[i]['at']
    def path(j,scale):
        a=[math.log(float(p)) for p in prices[j-62:j+1]]
        z=[v-math.fsum(a)/63 for v in a]
        return [u/(math.sqrt(math.fsum(v*v for v in z)/63) if scale else 1) for u in z]
    for key in ['E','D','Ea','Da']:
        pool=[]
        x=path(t,len(key)==1)
        for h in range(2,i):
            j=ev[h]['at']
            if h//2==i//2 or days[j]+timedelta(days=91)>=days[t-62]:
                continue
            if len({(d.year,d.month) for d in days[:j+1]})<14:
                continue
            y=path(j,len(key)==1)
            pool.append((matrix(x,y) if key[0]=='D' else math.dist(x,y),j,h))
        chosen=[]
        for v,j,h in sorted(pool):
            if any(h//2==g//2 or abs(j-k)<63 or abs((days[j]-days[k]).days)<91 for _,k,g in chosen):
                continue
            chosen.append((v,j,h))
            if len(chosen)==5:
                break
        assert r[key+'_dates'].split('|')==[str(days[j]) for _,j,_ in chosen]
        assert all(math.isclose(u,float(v),rel_tol=1e-8) for (u,_,_),v in zip(chosen,r[key+'_distances'].split('|')))
        assert [int((ev[h+1]['confirmed']-days[j]).days<=91) for _,j,h in chosen]==list(map(int,r[key+'_outcomes'].split('|')))
    for s in csv.DictReader((out/'aggregate.csv').open()):
        k=s['arm']
        if k.startswith('vote_'):continue
        score=math.fsum((float(t['p_'+k])-float(t['outcome']))**2 for t in rows)/len(rows)
        assert abs(score-float(s['brier']))<1e-12
    print('first four neighbor sets, 20 distances and outcomes, nine Brier scores verified')

if __name__=='__main__':
    audit(Path(sys.argv[1]),sys.stdin.buffer.read())
