"""Post-run independent checks of ledger and aggregates. No model selection."""
from datetime import date
import csv
import json
import math
from pathlib import Path
from statistics import mean,pstdev
import sys


def month(s):
    return (int(s[:4])-1871)*12+int(s[5:7])-1


def check(monthly,ledger):
    saved=json.loads(Path('results.json').read_text())
    with open(monthly) as f:
        prices=[float(p) for _,p in csv.reader(f)]
    with open(ledger) as f:
        rows=list(csv.DictReader(f))
    lows=set()
    for i in range(26,len(prices)-12):
        v=prices[i]
        if (all(v<=a for a in prices[i-5:i+6]) and
            any(a/v-1>=.05 for a in prices[i-6:i]) and
            any(a/v-1>=.16 for a in prices[i+1:i+13])):
            lows.add(i)
    past=[]
    alerts=[]
    for j,row in enumerate(rows):
        i=month(row['origin'])
        assert i==708+j and month(row['publication'])==i+15
        assert month(row['target_start'])==i+1 and month(row['target_end'])==i+3
        assert int(row['y'])==int(bool(lows.intersection([i+1,i+2,i+3])))
        if len(past)>=120:
            assert float(row['cut'])==sorted(past)[9*len(past)//10]
            if float(row['U'])>=float(row['cut']):
                alerts.append(j)
        else:
            assert not row['cut']
        past.append(float(row['U']))
    firsts=[v for i,v in enumerate(alerts) if not i or v-alerts[i-1]>2]
    assert len(firsts)==saved['ranks']['long']['groups']
    assert sum(int(rows[i]['y']) for i in firsts)==saved['ranks']['long']['group_hits']
    for key,start in [('long',0),('daily',600),('native',720)]:
        subset=rows[start:]
        data=saved['panels'][key]
        positives={k for r in subset for k in lows if 1<=k-month(r['origin'])<=3}
        assert len(positives)==data['episodes']
        for name,metrics in data['models'].items():
            a=[float(r[name]) for r in subset if r['y']=='1']
            b=[float(r[name]) for r in subset if r['y']=='0']
            auc=sum((1 if u>v else .5 if u==v else 0) for u in a for v in b)/(len(a)*len(b))
            assert abs(auc-metrics['roc'])<1e-12
            assert abs(mean([(1-v)**2 for v in a]+[v*v for v in b])-metrics['bs'])<1e-12
    for f in saved['folds']:
        if not f['K']:
            continue
        year=f['year']
        hist=[r for r in rows if int(r['publication'][:4])<year]
        assert len(hist)==f['oof']
        a,b=f['K']
        def logodds(r):
            p=float(r['U'])
            return math.log(p/(1-p))
        x=list(map(logodds,hist))
        err=[1/(1+math.exp(-a-b*v))-int(r['y']) for v,r in zip(x,hist)]
        assert abs(mean(err))<1e-6
        assert abs(mean(v*w for v,w in zip(x,err))+.2*b*pstdev(x)**2)<1e-6
        for r in rows:
            if year<=int(r['origin'][:4])<year+5:
                assert abs(float(r['K'])-1/(1+math.exp(-a-b*logodds(r))))<1e-12
    print('Ledger, target IDs, thresholds, ROC, Brier and recalibration checks passed')


if __name__=='__main__':
    check(*sys.argv[1:])
