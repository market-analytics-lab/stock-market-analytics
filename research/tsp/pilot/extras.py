"""Attribution only. Fixed remaining orders, no signal refits."""
from pilot import *
from tsp_research.policy import mix

def main(folder,config,out):
    assert not out.resolve().is_relative_to(REPO)
    nav,xs=intake(folder)
    days=list(nav)
    fs=tape(xs)
    initial=D(config['initial_usd'])
    pay=payroll('2006-01-01',STOP,days,config['basic_pay_annual_usd'],rate=config['base_employee_pct'])
    def read(name):
        return list(csv.DictReader((out/(name+'.csv')).open()))
    m={x['arm']:x for x in read('metrics') if x['mode']=='base'}
    def amount(k):return D(m[k]['balance'])
    ends=[x['date'] for x in read('monthly') if x['arm']=='B100' and x['mode']=='base']
    assert len(ends)==61
    for k,f in [('B100',C),('BG',G),('BL','L 2040')]:
        units=initial/nav[START][f]+sum(p['flow']/nav[p['post']][f] for p in pay)
        assert abs(units*nav[STOP][f]-amount(k))<D('.005')
        no=next(v for v in read('metrics') if v['mode']=='none' and v['arm']==k)
        assert abs(initial*nav[STOP][f]/nav[START][f]-D(no['balance']))<D('.005')
    rows=[]
    summary={}
    strata=[]
    for k in active:
        ref=control[k]
        r=path(k,fs,nav,days,initial,pay,{})
        assert r['balance']==amount(k)
        b=path(ref,fs,nav,days,initial,pay,{})
        metric='R' if k=='P1' else 'W'
        score=ev.paired(r,b,ends)[metric]
        dist=[]
        for f in fs.values():
            if k=='P1' and f.weekly or k=='B10' and f.monthly:
                n=39 if k=='P1' else 10
                dist.append(abs(float(f.trend(n,k=='P1')/(n*f.close-f.trend(n,k=='P1'))))*1e4)
            if k=='BR3' or k=='P3' and f.monthly:
                dist.append(min(abs(1-float(f.close/f.high)-v) for v in ([.1,.2] if k=='BR3' else [.1]))*1e4)
        # Strata use only prior month-end state. Volatility and momentum kept continuous.
        groups={}
        for i,d in enumerate(ends[:-1]):
            j=list(xs).index(d)
            a=np.array(list(xs.values())[j-21:j+1],float)
            depth=float(1-xs[d]/max(list(xs.values())[:j+1]))
            prev=max(t for t in xs if t[:7]==str(int(d[:4])-1)+d[4:7])
            vol=np.diff(np.log(a)).std(ddof=1)*np.sqrt(252)
            mom=float(xs[d]/xs[prev]-1)
            yr=ends[i+1][:4]
            for g in [yr,'crisis' if '2007'<=yr<='2009' else 'outside',('shallow','10-20','20+')[int(depth>=.1)+int(depth>=.2)],'mom+' if mom>=0 else 'mom-', 'vol20+' if vol>=.2 else 'vol<20']:
                groups.setdefault(g,[]).append(score[i])
            strata.append(dict(arm=k,start=d,prior_depth=depth,prior_vol=vol,prior_12m=mom,score=score[i]))
        ts=trades(r,nav)
        assert sorted((t["request"],t["post"]) for t in ts if t["kind"]=="elect")==sorted((e["election"],x["day"]) for x in r["daily"] for e in x["requests"] if "election" in e)
        spans=[]
        for t in ts:
            if k=='B10' and t['kind']=='elect':continue
            if t['C_target']==dict(P1=40,B10=0,BR3=90,P3=100)[k] or k=='BR3' and t['reason']=='deploy':
                if not spans or spans[-1][1]:spans.append([t['post'],None])
            elif spans and not spans[-1][1]:spans[-1][1]=t['post']
        if k=='P3':
            spans=[(a,z) for a,z in spans if any(a<=p['post']<(z or '9999') for p in pay)]
        effects=[]
        for a,z in spans:
            end=z or STOP
            keep=[o for o in r['orders'] if not a<=o.at[:10]<(z or '9999')]
            shadow=simulate(nav,days,initial,mix(80),pay,keep)
            diff=float(r['balance']-shadow['balance'])
            effects.append(diff)
            def series(y):return {x['day']:float(x['unit']) for x in y['daily'] if 'unit' in x}
            u,v=series(r),series(shadow)
            times=[a]+[d for d in ends if a<d<end]+[end]
            parts=[(np.log(u[h]/u[l]/(v[h]/v[l])),nav[h][C]>nav[l][C]) for l,h in zip(times,times[1:])]
            rows.append(dict(arm=k,start=a,end=end,censored=z is None,sessions=days.index(end)-days.index(a),
                incremental_terminal=diff,without_vs_control=shadow['balance']-amount(ref),
                without_score=ev.paired(shadow,b,ends)[metric].mean(),
                relative_positive_C_log=sum(w for w,pos in parts if pos),
                relative_other_log=sum(w for w,pos in parts if not pos)))
        summary[k]=dict(closest_bp=min(dist),within5=sum(x<=5 for x in dist),decisions=len(dist),
            episodes=len(spans),largest_abs_wealth_share=max(map(abs,effects))/sum(map(abs,effects)),
            by_group={g:[len(l),float(np.mean(l))] for g,l in groups.items()},
            fraction={f:float(m[k][f]) for f in ['cagr','max_dd','msd','upside','down_capture','c_weight','turnover']})
        # Monthly score clusters, merging shared months. Keep full original path elsewhere.
        clusters=[]
        for a,z in spans:
            ix={i for i,d in enumerate(ends[1:]) if d>=a and ends[i]<(z or STOP)}
            if clusters and clusters[-1]&ix:clusters[-1]|=ix
            else:clusters.append(ix)
        vals=[float(sum(score[i] for i in sorted(ix))) for ix in clusters]
        v=summary[k]
        v.update(cluster_scores=vals,largest_absolute_share=max(map(abs,vals))/sum(map(abs,vals)),
                 omitted_means=[float(np.delete(score,sorted(ix)).mean()) for ix in clusters])
        if k in ('B10','P1'):
            delayed=[]
            for o in r['orders']:
                if o.at[:10] in [z for a,z in spans]:
                    o=replace(o,at=days[days.index(o.at[:10])+1]+'T10:00')
                delayed.append(o)
            late=simulate(nav,days,initial,mix(80),pay,delayed)
            compare([r,late])
            v['late_restore_relative']=float(late['balance']/b['balance']-1)
            v['defensive_sessions']=sum(days.index(z)-days.index(a) for a,z in spans)
        v['rolling']={}
        for h in (12,36,60):
            dif=[float(D(t[k])-D(t[ref])) for t in read('rolling') if int(t['months'])==h]
            assert len(dif)==61-h
            v['rolling'][h]=[len(dif),len(dif[::h]),sum(x>0 for x in dif),min(dif)/float(initial),max(dif)/float(initial)]
        if k=='BR3':
            assert all(abs(float(x['weight'])-t['C_target'])<1e-10 for t in ts for x in r['trace'] if x['day']==t['post'])
        for mode in ('base','none'):
            for block,record in json.loads((out/'stats.json').read_text())[mode].items():
                if mode=='base' and k!='B10':
                    assert abs(score.mean()-record['effect'][['P1','BR3','P3'].index(k)])<1e-12
                for i,p in enumerate(sorted(record['raw'])):
                    assert abs(sorted(record['holm'])[i]-min(1,max((5-j)*x for j,x in enumerate(sorted(record['raw'])[:i+1]))))<1e-12
    tickets=read("orders")
    for t in tickets:
        if t["kind"]=="elect":t["status"]="effective"
    csvout(out/"transactions.csv",tickets)
    csvout(out/'episodes.csv',rows)
    csvout(out/'strata.csv',strata)
    (out/'audit.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':
    main(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3]))
