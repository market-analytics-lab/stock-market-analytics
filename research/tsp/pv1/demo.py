from journal import *
import sys
DAYS=[date(2008,1,1)+timedelta(days=i) for i in range(560) if (date(2008,1,1)+timedelta(days=i)).weekday()<5]
def data(i):
    return [100 if i<220 else 80 if i<245 or 333<=i<350 or i>=378 else 110,100+i%30,100+i/100]
def run(folder):
    folder.mkdir()
    path=folder/'example.jsonl'
    j=Journal(path,DAYS)
    for i,d in enumerate(DAYS[:396]):
        j.receive(d,stamp(d,17),data(i))
        if i==230:j.receive(DAYS[223],stamp(d,18),[82,122,101],'second')
        if i==240:
            tip=j.tip
            j.close()
            j=Journal(path,DAYS,tip)
        for m in ['P1','B10']:
            if (d.weekday()==4 if m=='P1' else d.month!=DAYS[i+1].month):
                j.issue(i,m)
                if i>=300:j.issue(i,m,'v2')
        for q in j.rows('signal'):
            if q['maturity']==str(d):j.verify(q['id'],d)
        if i==395:
            for m in ('Equity','Bills','B80','P1','B10'):j.paper(m,'v1',d)
    summary=dict(tip=j.tip,counts={k:len(j.rows(k)) for k in ['receipt','signal','verification','paper']},
        clocks={q['id']:q['status'] for q in j.rows('signal') if q['clock']},
        verified={r['origin']:r['status'] for r in j.rows('verification')},
        support={m+'-'+c:support(j,m,'v1',c) for m,c in [('P1','exit'),('P1','review'),('B10','exit')]})
    j.close()
    j=Journal(folder/'gap.jsonl',DAYS)
    for i,d in enumerate(DAYS[:251]):
        if i not in (218,223):j.receive(d,stamp(d,17),data(i))
        if d.weekday()==4:j.issue(i,'P1')
        if i==223:j.receive(d,stamp(d,21),data(i))
    summary['gap_tip']=j.tip
    j.close()
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]))
