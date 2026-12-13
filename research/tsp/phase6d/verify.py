"""Post-run independent replay using weekly grouping, NAV ratios and cash weights."""
import csv
import json
from datetime import date
from pathlib import Path
from statistics import fmean
import sys


def close(a,b):
    assert abs(a-b)<1e-8,(a,b)


def verify(spx,private):
    result=json.loads(Path('results.json').read_text())
    with open(private) as f:
        rows=sorted((r['Date'],float(r['C Fund']),float(r['G Fund']))
                    for r in csv.DictReader(f) if r['Date']>='2005-12-30')
    days,c,g=map(list,zip(*rows))
    assert days[-1]=='2010-12-31'
    weeks={}
    with open(spx) as f:
        for day,v in csv.reader(f):
            if '2004'<=day<='2010-12-31':
                weeks[date.fromisoformat(day).isocalendar()[:2]]=(day,float(v))
    previous=None
    transitions=[]
    for j,(day,v) in enumerate(weeks.values()):
        if day<=days[0]:
            continue
        target=40 if v<fmean(x[1] for x in list(weeks.values())[j-38:j+1]) else 100
        if target!=previous and previous is not None:
            transitions.append((day,next(d for d in days if d>day),target))
        previous=target
    assert transitions==[(e['observation'],e['fill'],e['target']) for e in result['events']]
    for e in result['events']:
        i=days.index(e['fill'])
        assert days[i+63]==e['end'] and days[i+1]==e['first']
        for k,nav in [('c',c),('g',g)]:
            value=1.
            for j in range(i+1,i+64):
                value*=nav[j]/nav[j-1]
            close(value-1,e[k])
        close(min(c[i:i+64])/c[i]-1,e['worst'])
        assert e['success']==(e['worst']<=-.10 if e['kind']=='exit' else e['c']>e['g'])
    switches={e['fill']:e['target']/100 for e in result['orders'] if e['status']=='posted'}
    for s in result['spells']:
        i,j=days.index(s['start']),days.index(s['restored'])
        x,y=.4,.6
        value=[1.]
        for k in range(i+1,j+1):
            x*=c[k]/c[k-1]
            y*=g[k]/g[k-1]
            value.append(x+y)
            if days[k] in switches:
                w=switches[days[k]]
                x,y=w*value[-1],(1-w)*value[-1]
        low=min(range(i,j+1),key=lambda k:c[k])
        close(s['actual'],x+y-1)
        close(s['net'],value[-1]-c[j]/c[i])
        close(s['participation'],(value[-1]/value[low-i]-1)/(c[j]/c[low]-1))
        close(s['cushion'],value[low-i]-c[low]/c[i])
    print(len(transitions),'transition, horizon and',len(result['spells']),'spell checks passed')


if __name__=='__main__':
    verify(*sys.argv[1:])
