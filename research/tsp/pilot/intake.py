from study import *
from pathlib import Path
from tsp_research.cli import check
def intake(folder):
    spx,private=folder/'spx',folder/'nav'
    _,_,meta=load(spx,private)
    assert meta["nav_hash"]==json.loads((ROOT/"phase6d/results.json").read_text())["coverage"]["nav_hash"]
    quotes=prices(private.read_bytes())[0]
    nav={d:{k:v[k] for k in (C,G,'L 2040')} for d,v in quotes.items() if d>=START}
    ends={s[:4]:s for s in nav}
    for r in csv.DictReader((ROOT/'phase3/references.csv').open()):
        y=r['period']
        if y in ends and y>'2005':
            for k in nav[START]:
                assert check(nav[ends[str(int(y)-1)]][k],nav[ends[y]][k],D(r[k]))
    xs={s:D(v) for s,v in csv.reader(spx.open())}
    assert len(xs)==13553 and min(xs)=='1957-03-04' and max(xs)==STOP and min(xs.values())>0
    assert meta['spx_hash']==json.loads((ROOT/'phase6d/results.json').read_text())['coverage']['spx_hash']
    q={(s[:4],(int(s[5:7])-1)//3):v for s,v in xs.items() if s>START}
    ref='1294.83 1270.20 1335.85 1418.30 1420.86 1503.35 1526.75 1468.36 1322.70 1280.00 1166.36 903.25 797.87 919.32 1057.08 1115.10 1169.43 1030.71 1141.20 1257.64'
    assert len(q)==20 and [(k,v,w) for (k,v),w in zip(q.items(),ref.split()) if round(v,2)!=D(w)]==[(('2006',0),D('1294.87'),'1294.83')]
    return nav,xs
