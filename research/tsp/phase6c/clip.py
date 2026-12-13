"""Export completed development months before analysis."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parents[3]
raw=(root/'spx-history-data.js').read_bytes()
if 'spx-history-data.js '+hashlib.sha256(raw).hexdigest() not in (root/'research/tsp/phase1/snapshot.txt').read_text():
    raise ValueError('source drift')
prefix,sep,_=raw.split(b'monthly: [',1)[1].partition(b',["2011-')
if not sep:
    raise ValueError('no boundary')
for d,p in json.loads(b'['+prefix+b']',parse_float=str):
    if d>'2010-12-01':
        raise ValueError('leak')
    print(d,p,sep=',')
