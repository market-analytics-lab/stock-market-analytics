"""Private source receipt, clipping and checks. Never return whole files."""
import csv,hashlib,zipfile
from datetime import date
from pathlib import Path
from collections import defaultdict
import numpy as np

SHA={
'ff.zip':'22ddbe90cb8a14084074524f6c5c2b7d64f79ae31c7575143cefc0e68e0199fa',
'month.zip':'f1a8f8fbe751f733e5d4382744cbf0732160a288f10af8aba400867d8fa029ba',
'olddaily.zip':'2ea687afb4b1b8f75c67bcb8b414a6bc5510e42d36b8671335b0fced2ae3b985',
'old.zip':'fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2',
'cpi.csv':'f6db628852b6dc4cb4a7b5c881ccaba61f2ea12edbf7fb16df564b3017be4876',
'dates':'3f878bd68182ca733fca6594a427c38cfa6ff2ab7b056b5ac7ef4cdb2ee93f64'}
MONTHS=[f'{y}{m:02}' for y in range(1927,2011) for m in range(1,13)]

def extract(lines,n):
    r={}
    for line in lines:
        fields=line.strip().split(',')
        d=fields[0]
        if len(d)!=n or not d.isdigit() or not '1927'<=d[:4]<='2010':
            continue
        if len(fields)!=5 or d in r:
            raise ValueError('duplicate or layout')
        x,y=map(float,(fields[1],fields[-1]))
        if not np.isfinite([x,y]).all() or min(x,y)<=-99.99 or x+y<=-100:
            raise ValueError('invalid return')
        r[d]=np.array([x+y,y])/100
    if list(r)!=sorted(r):
        raise ValueError('order')
    return r

def load(folder):
    for k,v in SHA.items():
        if hashlib.sha256((folder/k).read_bytes()).hexdigest()!=v:
            raise ValueError('changed '+k)
    def get(file,n):
        with zipfile.ZipFile(folder/file) as z:
            return extract(z.read(z.namelist()[0]).decode().splitlines(),n)
    d,m=get('ff.zip',8),get('month.zip',6)
    old,om=get('olddaily.zip',8),get('old.zip',6)
    assert list(old)==list(d) and list(m)==list(om)==MONTHS and len(d)==22229
    assert [s for s in d if s>='19570304']==[r[0].replace('-','') for r in csv.reader((folder/'dates').read_text().splitlines())]
    dates=[date.fromisoformat(k) for k in d]
    assert not any(t.weekday()==6 for t in dates)
    assert [str(b) for a,b in zip(dates,dates[1:]) if (b-a).days>5]==['1933-03-15','2001-09-17']
    cpi={k[:7].replace('-',''):float(v) for k,v in list(csv.reader((folder/'cpi.csv').read_text().splitlines()))[1:] if '1927'<=k[:4]<='2010'}
    assert list(cpi)==MONTHS and min(cpi.values())>0 and cpi['201012']==219.179
    qc=dict(days=len(d),saturdays=sum(t.weekday()==5 for t in dates),months=len(m))
    for label,ds,ms in [('CIZ',d,m),('FIZ',old,om)]:
        g=defaultdict(list)
        for k,v in ds.items():g[k[:6]].append(v)
        assert list(g)==MONTHS
        diff=np.array([np.prod(1+np.array(g[k]),axis=0)-1-ms[k] for k in ms])*10000
        qc[label]=dict(median_abs_bp=np.median(abs(diff),0).tolist(),max_abs_bp=abs(diff).max(0).tolist(),
                       evaluation_mean_bp=diff[240:].mean(0).tolist(),evaluation_max_bp=abs(diff[240:]).max(0).tolist())
        if label=='CIZ':
            b=np.array([.0001,.00005])
            bad=[s for s in ms if any(np.prod(1+np.array(g[s])-b,0)-1>ms[s]+b)
                 or any(np.prod(1+np.array(g[s])+b,0)-1<ms[s]-b)]
            assert bad==['193109']
    for name,cur,past in [('day',d,old),('month',m,om)]:
        v=np.abs(np.array([cur[s]-past[s] for s in cur]))
        qc[name]=dict(vintage_changes=(v>1e-12).sum(0).tolist(),max_change_bp=(v.max(0)*10000).tolist())
    return dates,np.array(list(d.values())),np.array(list(old.values())),np.array(list(cpi.values())),qc
