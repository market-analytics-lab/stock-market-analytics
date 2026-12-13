"""Only header and eligible rows go to the private working file."""
import json
import sys
from pathlib import Path
from tsp_research.catalog import ROOT,digest

raw=Path(sys.argv[1]).read_bytes()
if digest(raw)!=json.loads((ROOT/'phase2/manifest.json').read_text())['sha256']:
    raise ValueError('private source differs')
header,*rows=raw.splitlines()
sys.stdout.buffer.write(b'\n'.join([header]+[
    r for r in rows if b'2003-05-31'<=r.split(b',',1)[0]<=b'2010-12-31'])+b'\n')
