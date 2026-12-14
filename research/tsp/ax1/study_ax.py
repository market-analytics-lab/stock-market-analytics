from datetime import date
import csv,sys,json
from pathlib import Path
import numpy as np
import engine
from intake import load
from clocks import detail,fit,estimate,write
from tsp_research.catalog import REPO

CASES=[('base',0,0),('lag1',1,0),('lag2',2,0),('lag3',3,0),('cost5',0,5),('cost10',0,10),('FIZ',0,0)]
FIELDS='exit_equity exit_bills exit_excess bill_edge exit_loss exit_max_dd exit_underwater days advantage rebound_to_restore participation avoided_log missed_log review_equity review_bills review_excess review_loss review_max_dd rebound residual_days residual_excess shortfall'.split()

def summarize(rows):
    case,arm=rows[0]['case'],rows[0]['arm']
    ex=[q for q in rows if 'bill_edge' in q]
    full=[q for q in rows if 'advantage' in q]
    rev=[q for q in rows if 'beat' in q]
    def n(k,s):return sum(bool(q.get(k)) for q in s)
    def mean(k,s):return np.mean([q[k] for q in s]) if s else None
    def groups(s,field='group'):return len(set(q[field] for q in s))
    totals=[sum(q['active_log'] for q in full if q['xgroup']==g) for g in sorted(set(q['xgroup'] for q in full))]
    pos=sorted([t for t in totals if t>0],reverse=True)
    def concentration(k):return sum(pos[:k])/sum(pos) if pos else None
    def rate(k,s):return n(k,s)/len(s) if s else None
    r=dict(case=case,arm=arm,exits=len(rows),mature=len(ex),clusters=groups(ex),
        equity_behind=len(ex)-n('false_exit',ex),false=n('false_exit',ex),false_rate=rate('false_exit',ex),
        deep=n('exit_deep',ex),deep_lagging=sum(q['exit_deep'] and not q['false_exit'] for q in ex),
        shallow_lagging=sum(not q['exit_deep'] and not q['false_exit'] for q in ex),
        below_entry=sum(q['exit_equity']<0 for q in ex),mean_exit_excess=mean('exit_excess',ex),
        mean_worst=mean('exit_loss',ex),complete=len(full),beat_equity=sum(q['advantage']>0 for q in full),
        whipsaws=n('whipsaw',full),premature=n('premature',full),
        mature_restores=sum(q['premature'] is not None for q in full),no_regain=len(rows)-n('regain',rows),
        recovery_groups=groups(full,'xgroup'),net_log=sum(totals),top1=concentration(1),top3=concentration(3),
        omit_min=sum(totals)-max(totals),omit_max=sum(totals)-min(totals),
        sum_avoided_log=sum(q['avoided_log'] for q in full),sum_missed_log=sum(q['missed_log'] for q in full),
        sum_flat_log=sum(q['flat_log'] for q in full),eligible=n('review',rows) if arm=='X-F39' else None,
        prior_restore=sum(q.get('review_status')=='restored' for q in rows) if arm=='X-F39' else None,
        reviews=len(rev) if arm=='X-F39' else None,review_groups=groups(rev) if rev else None,
        immediate=n('immediate',rev) if rev else None,review_wins=n('beat',rev) if rev else None,
        review_rate=rate('beat',rev),review_mean=mean('review_excess',rev),review_deep=n('review_deep',rev) if rev else None,
        breach=n('breach',rev) if rev else None,mean_shortfall=mean('shortfall',rev))
    stats=[]
    def add(key,sub,field):
        v=[q[field] for q in sub if q.get(field) is not None]
        if v:
            a,b,c,d,e=np.percentile(v,[0,25,50,75,100])
            stats.append(dict(case=case,arm=arm,sample=key,field=field,n=len(v),mean=np.mean(v),
                              min=a,p25=b,median=c,p75=d,max=e))
    for k in FIELDS:add('all',rows,k)
    for key,pop,flag,fields in [('deep',ex,'exit_deep',['exit_excess','exit_loss','exit_underwater','false_exit']),
         ('breach',rev,'breach',['review_excess','review_loss','beat']),
         ('immediate',rev,'immediate',['review_excess','shortfall','beat']),
         ('positive',full,'advantage',['advantage','days'])]:
        for b in [0,1]:
            sub=[q for q in pop if (q[flag]>0)==b]
            for k in fields:
                if k=='false_exit':sub=[dict(q,false_exit=int(q[k])) for q in sub]
                add(key+str(b),sub,k)
    return r,stats

def run(folder,out):
    if out.resolve().is_relative_to(REPO):raise ValueError('private output only')
    d,main,old,_,_=load(folder)
    assert d[-1].isoformat()=='2010-12-31'
    start=d.index(date.fromisoformat('1946-12-31'))
    end=len(d)-1
    out.mkdir(exist_ok=False)
    with (Path(__file__).resolve().parents[1]/'x01/results.csv').open() as f:
        frozen={(r['case'],r['arm']):r for r in csv.DictReader(f)}
    ledger=[];summary=[];stats=[]
    for case,lag,cost in CASES:
        ret=old if case=='FIZ' else main
        index=np.cumprod(1+ret,axis=0)
        mo,sig=engine.plan(d,index[:,0])
        weeks=engine.calendar(d)[1]
        me=[t for t in mo if t>=start]
        for k in engine.TACT:
            tickets=engine.orders(k,d,mo,sig,start,end,lag)
            v,w,book=engine.replay(ret,k,start,end,tickets,cost)
            ref=frozen[case,k]
            assert len(book)==int(ref['orders']) and abs(v[-1]-float(ref['wealth']))<1e-9
            sp,_=engine.episodes(d,book,v,index[:,0],start,end,me)
            rows=detail(case,k,d,index,start,mo,weeks,sp,book,v,cost,lag)
            if case=='base' and k=='X-F39':
                write(out/'folds.csv',fit(rows))
                report=estimate(rows,out)
                (out/'inference.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
            a,b=summarize(rows)
            summary.append(a);stats.extend(b)
            ledger.extend(rows)
    write(out/'results.csv',summary)
    write(out/'distribution.csv',stats)
    cols=list(dict.fromkeys(k for q in ledger for k in q if k not in ('i','a')))
    write(out/'events.csv',[{k:q.get(k) for k in cols} for q in ledger])

from datetime import date
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
