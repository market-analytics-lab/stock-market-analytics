"""Post-run checks only. No parameter changes or alternative forecasts."""
import csv
from datetime import date,timedelta
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
import sys
import numpy as np
from score import landmarks,predict
from swings import detect,spells

raw=sys.stdin.buffer.read()
result=json.loads(Path('results.json').read_text())
assert sha256(raw).hexdigest()==result['clipped_sha256']
tape=list(csv.reader(raw.decode().splitlines()))
d=[date.fromisoformat(t) for t,p in tape]
p=[Decimal(v) for t,v in tape]
rows=list(spells(detect(d,p),d[-1]))
# Independent interval scans from each previous confirmation including unfinished tail.
start=0
previous=None
found=[]
for i,v in enumerate(p):
    segment=p[start:i+1]
    if previous!='high' and 100*v<=92*max(segment):
        previous='high'
        j=start+segment.index(max(segment))
    elif previous!='low' and 100*v>=108*min(segment):
        previous='low'
        j=start+segment.index(min(segment))
    else:
        continue
    found.append((previous,j,i))
    start=i
assert found==[(r['direction'],r['ix'],r['at']) for r in rows]
assert len(found)==result['events']
for r in rows:
    assert detect(d[:r['at']+1],p[:r['at']+1])[-1]['ix']==r['ix']
data=list(landmarks(d,p,rows))
loss={k:{} for k in result['forecast']['scores']}
held=[]
for fold in result['forecast']['folds']:
    if not fold['eligible']:
        continue
    yr=fold['year']
    train=[r for r in data if (r['t']+timedelta(weeks=13)).year<yr]
    test=[r for r in data if r['t'].year==yr]
    held.extend(test)
    pred=predict(train,test)
    for j,r in enumerate(test):
        e=rows[r['id']]
        end=r['t']+timedelta(weeks=13)
        assert end<=d[-1] and r['t']>=e['confirmed']
        y=0
        if e['next_size']:
            nxt=rows[r['id']+1]
            assert r['t']<nxt['confirmed']
            if nxt['confirmed']<=end:
                y=1 if nxt['size']=='S' else 2
        assert y==r['y']
        for k,arr in pred.items():
            v=arr[j]
            assert abs(sum(v)-1)<1e-10 and min(v)>=0
            loss[k].setdefault(e['id'],[]).append(1-2*v[y]+sum(x*x for x in v))
for k,by in loss.items():
    assert abs(mean(map(mean,by.values()))-result['forecast']['scores'][k]['brier'])<1e-12
x=np.array([r['x'] for r in held])
print('Confirmed events and prefixes',len(found),'scored landmarks',len(held))
print('Age (log weeks) correlation with elapsed sessions, days',np.corrcoef(x[:,[0,8,10]].T)[0,1:])
print('Gap correlation between clocks',np.corrcoef(x[:,9],x[:,11])[0,1])
print('All four Brier scores reproduced from unchanged predictions')
