"""Clip bytes before decoding any bars. No user-selectable endpoint."""
from pathlib import Path
import hashlib
import json
import sys

root = Path(__file__).resolve().parents[3]
raw = (root/'spx-long-ohlc.js').read_bytes()
if 'spx-long-ohlc.js '+hashlib.sha256(raw).hexdigest() not in (root/'research/tsp/phase1/snapshot.txt').read_text():
    raise ValueError('unpinned archive')
prefix, sep, _ = raw.split(b'"daily":[',1)[1].partition(b',["2011-')
if not sep:
    raise ValueError('boundary missing')
for row in json.loads(b'['+prefix+b']',parse_float=str):
    if row[0] > '2010-12-31':
        raise ValueError('date leak')
    print(row[0],row[4],sep=',')
