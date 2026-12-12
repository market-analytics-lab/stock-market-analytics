"""Private scenario runner. Only fixed, predeclared passive controls."""
import csv
import gzip
import json
import sys
from pathlib import Path
from datetime import date
from .catalog import REPO, digest
from .reconcile import history
from .execution import Order
from .ledger import simulate, encode
from .payroll import payroll, D

C, G = 'C Fund','G Fund'
MIX = {f'B{p}':{C:p,G:100-p} for p in (80,60,50)}
BASE = {'B100':{C:100},'BG':{G:100},**MIX,'B80-flow':MIX['B80'],'BL':{'L 2040':100}}


def resets(days, weights):
    return [Order(b+'T10:00','allocate',weights,known=a+'T20:00')
            for a,b in zip(days,days[1:]) if a[:4]!=b[:4] and a!=days[0]]


def compare(group):
    keys={(x['open'],x['end'],x['initial'],x['flow_hash'],x['contributions'],
           x['receivable']) for x in group}
    if len(keys)!=1:
        raise ValueError('Unmatched cash flows')


def run(data, config, output):
    if output.resolve().is_relative_to(REPO):
        raise ValueError('Choose a private output directory')
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    results=[]
    for name,case in config['cases'].items():
        if not name.isidentifier():
            raise ValueError('Invalid case')
        year=case['year']
        end=case['end']
        date.fromisoformat(end)
        if not 2006<=year<=int(end[:4]) or end>max(data) or end not in data:
            raise ValueError('Unsupported interval')
        start=f'{year}-01-01'
        first=max(k for k in data if k<start)
        if 'opening_nav' in case:
            first=case['opening_nav']
            if first not in data or not start<=first<end:
                raise ValueError('Invalid opening date')
        days=[s for s in data if first<=s<=end]
        options=case.get('pay',{})
        if 'calendar' in options:
            options={**options,'calendar':{int(k):v for k,v in options['calendar'].items()}}
        reopen=case.get('reopen','2022-06-01')
        pays=[] if case.get('no_flow') else payroll(
            start,end,list(data),config['salary'],config['rate'],reopen=reopen,**options)
        if 'opening_nav' in case:
            if any(p['pay']<=first and (not p['post'] or p['post']>first) for p in pays):
                raise ValueError('Unresolved opening receivable')
            pays=[p for p in pays if p['pay']>first]
        if pays:
            with (output/(name+'-pay.csv')).open('w') as f:
                writer=csv.DictWriter(f,fieldnames=list(pays[0]))
                writer.writeheader()
                writer.writerows(pays)
        controls=BASE.copy()
        if first>='2020-07-01':
            controls['L2065']={'L 2065':100}
        group=[]
        for code,w in controls.items():
            orders=resets(days,w) if code in MIX else []
            stream=None
            if case.get('ledger'):
                stream=gzip.GzipFile(str(output/f'{name}-{code}.jsonl.gz'),'wb',
                                     compresslevel=3,mtime=0)
            def write(row):
                if stream:
                    stream.write((encode(row)+'\n').encode())
            try:
                result=simulate(data,days,config['initial'],w,pays,orders,
                                deposits_first=case.get('deposits_first',False),
                                lag=case.get('lag',0),reopen=reopen,emit=write)
            finally:
                if stream:
                    stream.close()
            if len(w)==1:
                fund=next(iter(w))
                if abs(result['twr']-float(data[end][fund]/data[first][fund]-1))>1e-11:
                    raise ArithmeticError('Buy and hold identity')
            if any(e['status'] not in ('posted','no-op') for e in result['events']):
                raise ArithmeticError('Inspect blocked annual rebalance')
            del result['daily']
            group.append(dict(case=name,control=code,checks=len(pays),
                              missed=sum(p['missed'] for p in pays),**result))
        compare(group)
        results.extend(group)
    (output/'summary.json').write_text(json.dumps(results,default=str,indent=2))
    with (output/'benchmarks.csv').open('w') as file:
        writer=csv.DictWriter(file,fieldnames=[k for k in results[0] if k!='events'],
                              extrasaction='ignore')
        writer.writeheader()
        writer.writerows(results)
    (output/'config.json').write_text(encode(config))
    return results


if __name__=='__main__':
    source,settings,folder=map(Path,sys.argv[1:])
    rows=run(history(source),json.loads(settings.read_text()),folder)
    (folder/'input.sha256').write_text(digest(source.read_bytes())+'\n')
    print(len(rows),'passive replays, illustrative execution')
