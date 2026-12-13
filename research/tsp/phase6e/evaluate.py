"""Run only on the physically clipped and hash-pinned development tape."""
import csv,sys,hashlib,json
from decimal import Decimal
from pathlib import Path
from collections import Counter
from tsp_research.development import sessions
from tsp_research.catalog import REPO
from analog import (date,np,detect,features,attach,walk,clusters,ARMS,PAIRS,PATHS)

def holm(p):
    j=np.argsort(p)
    ans=np.ones(len(p))
    ans[j]=np.minimum(1,np.maximum.accumulate(np.array(p)[j]*np.arange(len(p),0,-1)))
    return ans.tolist()


def support(g,y):
    return len(g)>=20 and min(sum(y),len(y)-sum(y))>=20


def resample(raw,g,b,out):
    sums=np.array([raw[ix].sum(0) for ix in g])
    sizes=np.array(list(map(len,g)))
    m=len(g)
    rng=np.random.Generator(np.random.PCG64(20261212))
    z=np.empty((9999,raw.shape[1]))
    for i in range(0,len(z),250):
        j=min(i+250,len(z))
        start=rng.integers(m,size=(j-i,(m+b-1)//b))
        ix=((start[:,:,None]+np.arange(b))%m).reshape(j-i,-1)[:,:m]
        z[i:j]=sums[ix].sum(1)/sizes[ix].sum(1)[:,None]
        record=dict(next_draw=j,seed_state=rng.bit_generator.state,
                    digest=hashlib.sha256(z[:j].tobytes()).hexdigest())
        (out/f'b{b}-{j}.json').write_text(json.dumps(record))
    mean=raw.mean(0)
    p=(1+np.sum(z-mean>=mean,axis=0))/10000
    return dict(interval=np.percentile(z,[2.5,97.5],axis=0).T.tolist(),raw=p.tolist(),holm=holm(p))


def write(file,rows):
    with file.open('x') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def analyze(rows,out):
    sample=[r for r in rows if 'pred' in r]
    if not sample:
        return dict(status='unavailable',holm_slots=[1.]*14)
    groups=clusters(sample)
    y=np.array([r['y'] for r in sample])
    prob={k:np.array([q['pred'][k] for q in sample]) for k in ARMS}
    prob.update({'vote_'+k:np.array([q['votes'][k] for q in sample]) for k in PATHS})
    loss={k:(p-y)**2 for k,p in prob.items()}
    scores=[]
    for k,p in prob.items():
        scores.append(dict(arm=k,n=len(y),positive=int(y.sum()),clusters=len(groups),
            observed=y.mean(),mean_forecast=p.mean(),brier=loss[k].mean(),
            skill_vs_B1=1-loss[k].mean()/loss['B1'].mean(),
            **{s:float(loss[k][[r['side']==s for r in sample]].mean())
               for s in ('low','high') if any(r['side']==s for r in sample)}))
    write(out/'aggregate.csv',scores)
    delta=np.array([loss[b]-loss[a] for a,b in PAIRS]).T
    trials=[]
    for (a,b),v in zip(PAIRS,delta.T):
        sums=np.array([v[ix].sum() for ix in groups])
        trials.append(dict(arm=a,ref=b,difference=v.mean(),share=None if not abs(sums).sum()
                        else max(abs(sums))/abs(sums).sum(),worst_sum=min(sums),
                        deletion=[(v.sum()-s)/(len(v)-len(ix)) if len(v)>len(ix) else None
                                  for s,ix in zip(sums,groups)]))
    inference={b:resample(delta,groups,b,out) for b in (2,4)} if support(groups,y) else None
    for i,ix in enumerate(groups):
        for j in ix:
            sample[j]['group']=i
    counts=Counter(q['side'] for q in sample)
    geometry={}
    for i,k in enumerate(['duration','amplitude']):
        geometry[k]={}
        for event in [0,1]:
            x=[q['S'][i] for q in sample if q['y']==event]
            geometry[k][event]=np.percentile(x,[25,50,75]).tolist() if x else None
    shared=[len({i for i,_,_ in q['neighbors']['E']}&{i for i,_,_ in q['neighbors']['D']}) for q in sample]
    return dict(first=sample[0]['t'],last=sample[-1]['t'],sides=counts,
        hits={s:sum(q['y'] for q in sample if q['side']==s) for s in counts},
        groups=[len(ix) for ix in groups],cycles=len({r['cycle'] for r in sample}),
        overlap=Counter(shared),ratio_quartiles=geometry,scores=scores,trials=trials,
        intervals=inference,unavailable_slots=[1.]*14 if inference is None else [],
        identical_votes=sum(q['votes']['E']==q['votes']['D'] for q in sample))


def export(rows,out):
    report=[]
    for q in rows:
        if q['t'].year<1980:
            continue
        row=dict(id=q['id'],side=q['side'],extreme=q['extreme'],confirmed=q['t'],
                 issued_ET=str(q['t'])+'T20:01',lag_days=q['lag'],end=q['end'],
                 parent=q['cycle'],cluster=q.get('group'),outcome=q['y'],
                 status='scored' if 'pred' in q else q.get('skip','training support'),
                 duration_ratio=q.get('S',[None,None])[0],amplitude_ratio=q.get('S',[None,None])[1])
        for k in ARMS:
            row['p_'+k]=q.get('pred',{}).get(k)
        for k in PATHS:
            matches=q.get('neighbors',{}).get(k,[])
            row[k+'_dates']='|'.join(str(rows[i]['t']) for i,_,_ in matches)
            row[k+'_distances']='|'.join(format(d,'.10g') for _,d,_ in matches)
            row[k+'_outcomes']='|'.join(str(y) for _,_,y in matches)
        report.append(row)
    write(out/'events.csv',report)


def load(raw):
    if hashlib.sha256(raw).hexdigest()!='3f878bd68182ca733fca6594a427c38cfa6ff2ab7b056b5ac7ef4cdb2ee93f64':
        raise ValueError('unverified tape')
    data=list(csv.reader(raw.decode().splitlines()))
    days=[date.fromisoformat(d) for d,p in data]
    prices=[Decimal(p) for d,p in data]
    if days[0]!=date(1957,3,4) or days[-1]!=date(2010,12,31) or [
            str(d) for d in days if d.year>=2004]!=list(sessions()):
        raise ValueError('calendar')
    return days,prices


if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    if out.is_relative_to(REPO.resolve()):
        raise ValueError('outside repository only')
    out.mkdir(exist_ok=False)
    days,p=load(sys.stdin.buffer.read())
    ev=detect(days,p)
    rows=features(days,p,ev)
    attach(rows,ev,days[-1])
    folds=walk(rows)
    ans=dict(sessions=len(days),events=len(ev),folds=folds,
             source_exclusions=Counter(q['skip'] for q in rows if 'skip' in q),
             analysis=analyze(rows,out))
    export(rows,out)
    (out/'results.json').write_text(json.dumps(ans,default=str,indent=2)+'\n')
