"""Independent exported-sample invariants without fitting additional models."""
import csv,sys,json
from datetime import date,timedelta
from pathlib import Path
from evaluate import load
from swings import detect

def check(path,raw):
    days,p=load(raw)
    ev=detect(days,p)
    lookup={s['confirmed']:s for s in ev}
    rows=list(csv.DictReader((path/'events.csv').open()))
    j=json.loads((path/'results.json').read_text())
    scored=[q for q in rows if q['status']=='scored']
    assert len(scored)==sum(j['analysis']['groups'])
    count=0
    for q in rows:
        t=date.fromisoformat(q['confirmed'])
        e=lookup[t]
        end=t+timedelta(days=91)
        assert e['id']==int(q['id']) and str(e['extreme'])==q['extreme']
        assert q['issued_ET']==str(t)+'T20:01' and q['end']==str(end)
        if end>days[-1]:
            assert q['status']=='censored'
            continue
        assert int(q['outcome'])==int(any(t<d<=end for d in lookup))
        if q['status']!='scored':
            continue
        for k in ('E','D','Ea','Da'):
            earlier=[date.fromisoformat(v) for v in q[k+'_dates'].split('|')]
            assert len(earlier)==5
            assert len({lookup[d]['id']//2 for d in earlier}|{e['id']//2})==6
            for a,b in zip(sorted(earlier),sorted(earlier)[1:]):
                assert (b-a).days>=91 and lookup[b]['at']-lookup[a]['at']>=63
            for d,y in zip(earlier,q[k+'_outcomes'].split('|')):
                assert d+timedelta(days=91)<days[e['at']-62]
                assert int(y)==int(any(d<s<=d+timedelta(days=91) for s in lookup))
                count+=1
    for i,a in enumerate(scored):
        for b in scored[i+1:]:
            if a['cluster']!=b['cluster']:
                assert a['end']<=b['confirmed'] and a['parent']!=b['parent']
    print(len(rows),'origin records,',len(scored),'scored,',count,'matched slots checked')

if __name__=='__main__':
    check(Path(sys.argv[1]),sys.stdin.buffer.read())
