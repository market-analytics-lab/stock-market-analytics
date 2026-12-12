"""Independent closing NAV, journal and control checks."""
import gzip
import json
import sys
from decimal import Decimal as D, localcontext
from pathlib import Path
from .ledger import fingerprint
from .payroll import cents
from .reconcile import history


def verify(data, folder):
    checked=entries=0
    with localcontext() as ctx:
        ctx.prec=48
        for row in json.loads((folder/'summary.json').read_text()):
            path=folder/(row['case']+'-'+row['control']+'.jsonl.gz')
            if not json.loads((folder/'config.json').read_text())['cases'][row['case']].get('ledger'):
                continue
            chain='0'*64
            total=D(row['initial'])
            previous={}
            unit=D(1)
            last=total
            outstanding=D(0)
            dates=[]
            with gzip.open(path,'rt') as stream:
                for line in stream:
                    log=json.loads(line)
                    day=log['day']
                    saved=log.pop('hash')
                    chain=fingerprint([chain,log])
                    if chain!=saved:
                        raise ValueError('Ledger chain failed')
                    outstanding+=sum(D(p['flow']) for p in log['pay'])
                    if 'balance' not in log:
                        continue
                    dates.append(day)
                    entries+=1
                    def mark(book):
                        return sum(D(q)*data[day][fund] for b in book.values()
                                   for fund,q in b.items())
                    before=mark(previous) if previous else total
                    value=mark(log['shares'])
                    posted=D(log['flow'])
                    outstanding-=posted
                    total+=posted
                    unit*=before/last
                    if (abs(value-before-posted)>D('1e-15') or
                            abs(value-D(log['balance']))>D('1e-15')
                            or abs(unit-D(log['unit']))>D('1e-20')
                            or outstanding!=D(log['receivable'])):
                        raise ArithmeticError('Independent repricing failed')
                    previous,last=log['shares'],value
            if (chain!=row['ledger_hash'] or cents(last)!=D(row['balance'])
                    or total!=D(row['initial'])+D(row['contributions'])
                    or dates!=[d for d in data if row['open']<=d<=row['end']]):
                raise ValueError('Incomplete or inconsistent ledger')
            checked+=1
    if not checked:
        raise ValueError('No daily ledgers')
    return dict(verified_ledgers=checked,valuations=entries)


if __name__=='__main__':
    print(verify(history(sys.argv[1]),Path(sys.argv[2])))
