"""Independent final value audit by backward accumulation over market sessions."""
from matched import *
from math import isclose
from bisect import bisect_right
from itertools import accumulate

def near(x,y):
    need(isclose(float(x),float(y),abs_tol=.0001,rel_tol=1e-11),f'{x} != {y}')

def read(folder,key):
    with (folder/(key+'.csv')).open() as f:return list(csv.DictReader(f))

def verify(folder,out):
    tapes,rf,_=inputs(folder)
    checks=read(out,'paychecks')
    sums=read(out,'aggregate')
    cycles=read(out,'cycles')
    annual=read(out,'years')
    need(len(sums)==24 and not json.loads((out/'audit.json').read_text())['failures'],'inspect unmatched panel')
    n=0
    for panel,start,signal,prices in tapes:
        dd=list(signal)
        highs=list(accumulate(signal.values(),max))
        bills=list(rf)
        rev=np.cumprod([1+rf[d]*.8 for d in bills[::-1]])[::-1].tolist()+[1.]
        cash0=sum(2100*rev[bisect_left(bills,date(y,1,1))] for y in range(start,2011))
        sessions=[d for d in prices if panel=='proxy' or str(d)!=PRICE_ONLY]
        for sm in sums:
            if sm['panel']!=panel:continue
            def subset(rows):
                return (r for r in rows if all(r[k]==sm[k] for k in ('panel','grid','lag')))
            cash=cash0
            retirement=0
            prior=0
            for r in subset(checks):
                if r['arm']!=sm['arm']:continue
                n+=1
                pay,post,filed,obs=[date.fromisoformat(r[k]) for k in ('payday','posted','filed','observed')]
                j=bisect_left(dd,filed.replace(day=1))-1
                need(dd[j]==obs and (signal[obs]/highs[j]<=.90)==bool(int(r['flag'])),'feature')
                need(sessions[bisect_left(sessions,pay)]==post,'posting')
                e=int(r['employee'])
                near(e,int(r['election'])*(35 if r['grid']=='pct' else 1))
                near(int(r['match']),min(e,105)+max(0,min(e,175)-105)/2)
                near(int(r['automatic']),35)
                if int(r['check'])==1:prior=0
                prior+=e
                need(prior==int(r['ytd']) and prior<=350*int(r['check'])+2100,'finite cash')
                cash-=(e-350)*.8*rev[bisect_right(bills,pay)]
                retirement+=(e+175)*prices[END]/prices[post]
            near(sm['cash'],cash)
            near(sm['retirement'],retirement)
            near(sm['household'],cash+.8*retirement)
            if sm['arm']=='half':
                near(sum(float(x['terminal']) for x in subset(annual)),sm['delta'])
                prev=None
                for g in subset(cycles):
                    need(prev is None or g['peak'][:4]>prev,'cluster overlap')
                    prev=g['through'][:4]
                    near(float(g['omit_delta'])+float(g['terminal']),sm['delta'])
    need(n==len(checks),'check inventory')
    print(n,'paycheck rows, 24 terminal paths independently reconciled')
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
