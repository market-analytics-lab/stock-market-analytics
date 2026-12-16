"""Registered descriptive attribution and independent group/flow controls."""
from verify import *
from collections import Counter

def summarize(out):
    years=read(out,'years')
    groups=read(out,'cycles')
    sums=read(out,'aggregate')
    cases=[]
    for p in ['proxy','TSP']:
        for grid in ('pct','usd'):
            for lag in ('0','1','2'):
                def subset(q):return [r for r in q if (r['panel'],r['grid'],r['lag'])==(p,grid,lag)]
                a=subset(years)
                s,h=subset(sums)
                g=subset(groups)
                for group in g:
                    marked=[y for y in a if group['peak'][:4]<=y['year']<=group['through'][:4]]
                    near(group['terminal'],sum(float(y['terminal']) for y in marked))
                    near(group['flags'],sum(int(y['flags']) for y in marked))
                near(h['complete'],sum(r['censored']=='0' and r['active']=='1' for r in g))
                near(h['flags'],sum(int(r['flags']) for r in g))
                near(h['delta'],sum(float(r['terminal']) for r in a))
                for key in ('employee','automatic','match','checks'):
                    near(h[key],s[key])
                    near(h[key],sum(int(y['half_'+key]) for y in a))
                for env in ('all','rising','middle','declining','correction','prolonged','rapid','on','off'):
                    sample=[r for r in a if env=='all' or env==r['regime'] or r.get(env)=='1' or
                            (env=='on' and int(r['flags'])) or (env=='off' and not int(r['flags']))]
                    n=len(sample)
                    def total(k):return sum(float(r[k]) for r in sample)
                    cases.append(dict(panel=p,grid=grid,lag=lag,environment=env,years=n,
                          positive=sum(float(r['cohort'])>0 for r in sample),
                          mean_december=total('cohort')/n if n else None,
                          mean_equity=total('cohort_stock')/n if n else None,
                          mean_interest=total('cohort_interest')/n if n else None,
                          terminal_effect=total('terminal') if n else None,
                          half_final_40=sum(r['half_last_pay']=='1400' for r in sample)))
    write(out,'environments',cases)
    print(len(cases),'environment rows, cycle sums and annual amounts verified')
if __name__=='__main__':summarize(Path(sys.argv[1]))
