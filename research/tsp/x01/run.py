"""Run X01 validation with the pinned local inputs only."""
from pathlib import Path
import csv,sys,json
from intake import load
from engine import *
from tsp_research.catalog import REPO,digest

def inference(scores,block,folder):
    """Phase 4 joint stationary algorithm with two depth and two active growth columns."""
    a=np.asarray(scores,dtype=float)
    if block not in (6,12,24) or a.ndim!=2 or a.shape[1]!=4 or len(a)<2 or not np.isfinite(a).all():
        raise ValueError('Score matrix')
    folder=Path(folder)
    if folder.resolve().is_relative_to(REPO):
        raise ValueError('Keep draws private')
    folder.mkdir(parents=True,exist_ok=False)
    rng=np.random.Generator(np.random.PCG64(20261212))
    n=len(a)
    draws=np.empty((9999,4))
    for start in range(0,9999,250):
        end=min(start+250,9999)
        idx=rng.integers(n,size=(end-start,n))
        new=rng.random(idx.shape)<1/block
        for j in range(1,n):
            idx[:,j]=np.where(new[:,j],idx[:,j],(idx[:,j-1]+1)%n)
        draws[start:end]=a[idx].mean(axis=1)
        record=dict(block=block,next_draw=end,state=rng.bit_generator.state,
                    input=digest(a.tobytes()),accumulator=digest(draws[:end].tobytes()))
        (folder/f'{end}.json').write_text(json.dumps(record,sort_keys=True))
    mean=a.mean(axis=0)
    raw=(1+np.sum(draws-mean>=mean,axis=0))/10000
    return dict(effect=mean.tolist(),ci=np.percentile(draws,[2.5,97.5],axis=0).T.tolist(),
                raw=raw[:2].tolist(),holm=holm(raw[:2]),floor=np.percentile(draws[:,2:],1.67,axis=0).tolist())

def holm(p):
    return [min(1.,max(float(x),2*min(p))) for x in p]

def dump(out,name,rows):
    with (out/(name+'.csv')).open('x') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def omit(k,groups,book,ret,me,ref,v,d):
    score=depth(ref[me-me[0]])[1:]**2-depth(v[me-me[0]])[1:]**2
    rows=[]
    for ix,(l,r,spans) in enumerate(groups,1):
        altered=[(s,t,p) for s,t,p,_ in book if p==1 or not any(a<=t<=b for a,b in spans)]
        x,_,_=replay(ret,k,me[0],me[-1],altered)
        drop=np.delete(score,np.arange(l,r))
        rows.append(dict(arm=k,cluster=ix,first_exit=d[spans[0][0]],last_end=d[spans[-1][1]],
            n=len(spans),score_sum=score[l:r].sum(),drop_score=drop.mean() if len(drop) else None,
            replay_R=np.mean(depth(ref[me-me[0]])[1:]**2-depth(x[me-me[0]])[1:]**2),
            without=x[-1],growth_without=x[-1]**(1/64)-1,
            wealth_factor=v[-1]/x[-1]))
    den=sum(abs(r['score_sum']) for r in rows)
    for row in rows:row['abs_share']=ratio(abs(row['score_sum']),den)
    return rows

def panels(ends,units,cpi):
    logs={k:np.diff(np.log(v)) for k,v in units.items()}
    eq=logs['Equity']
    weather={}
    for i,d in enumerate(ends[1:]):
        y=d.year
        era='1947-59' if y<1960 else '2000-10' if y>=2000 else str(y//10*10)+'s'
        groups=[era,str(y)]
        if i>=12:
            m=sum(eq[i-12:i])
            groups.append('bull' if m>=np.log(1.15) else 'bear' if m<=np.log(.85) else 'middle')
            if cpi[i]/cpi[i-12]>=1.05:groups.append('inflation')
        if eq[i]<=np.log(.90):groups.append('crash')
        if eq[i]>=np.log(1.1):groups.append('surge')
        for g in groups:weather.setdefault(g,[]).append(i)
    return [dict(period=g,months=len(ix),**{k:np.expm1(x[ix].mean()*(1 if g.isalpha() else 12))
            for k,x in logs.items()}) for g,ix in weather.items()]

def run(folder,out):
    if out.resolve().is_relative_to(REPO):raise ValueError('private output')
    out.mkdir(exist_ok=False)
    dates,ret,legacy,cpi,qc=load(folder)
    end=len(dates)-1
    start=next(i for i,d in enumerate(dates) if d.year==1947)-1
    cpi=cpi[239:]
    index=np.cumprod(1+ret,axis=0)
    ends,sig=plan(dates,index[:,0])
    me=np.array([i for i in ends if i>=start])
    mi=me-start
    assert len(me)==len(cpi)==769
    stats,spells,omitrows=[],[],[]
    units={}
    for case,lag,cost in [('base',0,0),('lag1',1,0),('lag2',2,0),('lag3',3,0),('cost5',0,5),('cost10',0,10),('FIZ',0,0)]:
        data=legacy if case=='FIZ' else ret
        idx=np.cumprod(1+data,axis=0) if case=='FIZ' else index
        signals=plan(dates,idx[:,0])[1] if case=='FIZ' else sig
        ref=None
        for k in OPEN:
            tickets=orders(k,dates,ends,signals,start,end,lag)
            v,w,book=replay(data,k,start,end,tickets,cost)
            if not cost:
                assert np.isclose(terminal(idx,k,start,end,tickets),v[-1],rtol=1e-10,atol=0)
            logs=np.diff(np.log(v[mi]))
            if k=='Equity':eq=logs
            if k=='Bills':bill=logs
            if k=='B80':ref=v
            b=np.diff(np.log(idx[me,1])) if k=='Equity' else bill
            m=measures(dates[start:],v,w,book,mi,b,eq,cpi[-1]/cpi[0])
            stats.append(dict(case=case,arm=k,pending=len(tickets)-len(book),**m))
            if case=='base':
                units[k]=v[mi]
                if k in TACT:
                    rows,groups=episodes(dates,book,v,index[:,0],start,end,me)
                    spells.extend(dict(arm=k,**r) for r in rows)
                    omitrows+=omit(k,groups,book,data,me,ref,v,dates)
    for name,rows in [('results',stats),('episodes',spells),('omissions',omitrows),
                      ('panels',panels([dates[j] for j in me],units,cpi)),
                      ('curves',[dict(day=dates[t],**{k:v[i] for k,v in units.items()}) for i,t in enumerate(me)])]:
        dump(out,name,rows)
    rolling=[]
    for i,j in enumerate(me[:-120]):
        stop=me[i+120]
        vals={k:terminal(index,k,j,stop,orders(k,dates,ends,sig,j,stop)) for k in OPEN}
        if not i:
            for k in OPEN:assert np.isclose(vals[k],units[k][120],rtol=1e-10)
        rolling.append(dict(start=dates[j],end=dates[stop],deflator=cpi[i]/cpi[i+120],**vals))
    dump(out,'rolling',rolling)
    x=units['B80']
    mat=np.array([depth(x)[1:]**2-depth(units[k])[1:]**2 for k in TACT]+
                 [12*np.diff(np.log(units[k]/x)) for k in TACT]).T
    boot={b:inference(mat,b,out/str(b)) for b in (12,6,24)}
    summary=dict(qc=qc,days=end-start,inflation=cpi[-1]/cpi[0],inference=boot)
    for k in TACT:
        active=[r for r in stats if r['arm']==k]
        passive=[r for r in stats if r['arm']=='B80']
        arms=[r for r in omitrows if r['arm']==k]
        j=TACT.index(k)
        a,b=active[0],passive[0]
        delta=np.array([r[k]-r['B80'] for r in rolling])
        gates=dict(depth=a['rms_depth']<=.9*b['rms_depth'],worst=a['max_dd']<=b['max_dd'],
            capture=a['upside']>=.85*b['upside'],point=a['cagr']-b['cagr']>=-.005,
            growth_bound=all(t['floor'][j]>-.005 for t in boot.values()),
            support=len(arms)>=10 and len(mat)/12>=10,
            concentration=max(r['abs_share'] for r in arms)<=.5,
            delete=all(r['drop_score']>0 and r['replay_R']>0 for r in arms),
            stress=all(h['rms_depth']<l['rms_depth'] for h,l in zip(active,passive)),
            inference=all(t['holm'][j]<.05 and t['ci'][j][0]>0 for t in boot.values()))
        summary[k]=dict(clusters=len(arms),gates={t:bool(v) for t,v in gates.items()},
            rolling=[len(delta),int((delta>0).sum()),float(delta.min()),float(delta.max())],
            disjoint=[len(delta[::120]),int((delta[::120]>0).sum())])
    (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[2]))
