"""Independent decimal audit and zero-return household reconciliation."""
from decimal import Decimal as D
import csv,sys
from pathlib import Path

def audit(path):
    def read(n):
        with (path/(n+'.csv')).open() as f:return list(csv.DictReader(f))
    a,b=read('scenarios'),read('checks')
    assert (len(a),len(b))==(36,938)
    pairs={}
    for r in a:
        rows=[q for q in b if (q['case'],q['policy'])==(r['case'],r['policy'])]
        assert len(rows)==int(r['checks'])
        used=match=auto=release=cash=0
        for q in rows:
            assert q['asof']<q['file']<=q['receipt']<q['period']<q['payday']
            basic=D(q['basic'])
            amount=min(basic*int(q['elected_pct'])/100,24500-used)
            m=min(amount,basic*D('.03'))+min(max(D(0),amount-basic*D('.03')),basic*D('.02'))/2
            used+=amount
            match+=m
            auto+=basic/100
            release+=max(0,basic/10-amount)
            cash+=max(0,amount-basic/10)
            assert [amount,m,used,basic/100]==[D(q[k]) for k in ['employee','match','ytd','auto']]
        assert [used,match,auto,4*auto-match,cash]==[D(r[k]) for k in ['employee','match','auto','missed','cash_needed']]
        r['released_base']=f'{release:.2f}'
        r['household_zero']='' if D(r['unfunded']) else f"{D(r['tracked'])+release:.2f}"
        if r['matched']=='True':
            assert used==D(r['budget']) and match==4*auto and not release
            pairs.setdefault(r['case'],[]).append((used,match,auto,r['household_zero']))
    assert len(pairs)==12 and all(len(z)==2 and z[0]==z[1] for z in pairs.values())
    with (path/'results.csv').open('x') as f:
        w=csv.DictWriter(f,list(a[0]),lineterminator='\n')
        w.writeheader();w.writerows(a)
    print('Validated 938 payroll rows and 12 paired budgets')
if __name__=='__main__':audit(Path(sys.argv[1]))
