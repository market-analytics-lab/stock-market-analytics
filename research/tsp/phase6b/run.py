"""Run with the pinned clipped CSV on stdin. Event inventory stays local."""
import csv
import hashlib
import json
from pathlib import Path
import sys
from decimal import Decimal
from datetime import date
from tsp_research.development import sessions
from tsp_research.catalog import REPO
from swings import detect,spells,life,summary
from score import evaluate


def write(path,rows):
    with path.open('x') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    target=Path(sys.argv[1]).resolve()
    if target.is_relative_to(REPO.resolve()):
        raise ValueError('keep local inventory outside repository')
    target.mkdir(exist_ok=False)
    raw=sys.stdin.buffer.read()
    tape=list(csv.reader(raw.decode().splitlines()))
    days=[date.fromisoformat(d) for d,p in tape]
    prices=[Decimal(p) for d,p in tape]
    if days[0]!=date(1957,3,4) or days[-1]!=date(2010,12,31) or [
            str(d) for d in days if d.year>=2004]!=list(sessions()):
        raise ValueError('calendar')
    rows=list(spells(detect(days,prices),days[-1]))
    write(target/'events.csv',rows)
    write(target/'life.csv',list(life(rows)))
    result=dict(clipped_sha256=hashlib.sha256(raw).hexdigest(),sessions=len(days),
                events=len(rows),complete_cycles=(len(rows)-1)//2,
                max_gap=max((b-a).days for a,b in zip(days,days[1:])),
                summary=summary(rows),forecast=evaluate(days,prices,rows))
    (target/'results.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
