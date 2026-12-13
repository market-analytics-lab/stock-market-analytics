from intake import intake,Path,C,G,START,STOP,D,frames,datetime,ET,date,csv,json
from adapter import replay
from tsp_research import evaluation as ev
from tsp_research.passive import BASE,MIX,resets,compare,simulate,payroll,REPO
from tsp_research.catalog import digest
from dataclasses import replace
import sys,numpy as np
from bisect import bisect_right

active=['B10','P1','P3','BR3']
arms=list(BASE)+['calendar','C-flow']+active
control=dict(B10='B80',P1='B80',P3='B80-flow',BR3='B80')


def tape(xs,case='base'):
    cal=list(xs)
    rel=[]
    for j,s in enumerate(cal):
        v=xs[s]
        if case=='alternate' and s=='2006-03-31':
            v=D('1294.83')
        if s=='2006-01-31' and case in ('missing','correction'):
            if case=='missing':
                continue
            rel.append((s,datetime.fromisoformat('2006-02-01T20:00').replace(tzinfo=ET),v))
            v*=D('1.0005')
        rel.append((s,datetime.fromisoformat(s+'T20:00').replace(tzinfo=ET),v))
    return {f.day:f for f in frames(cal+['2011-01-03'],rel,STOP) if f.day>START}


def shock(fs,key,bp):
    out={}
    for s,f in fs.items():
        a=1+D(bp)/10000
        if key=='peak':
            out[s]=replace(f,high=max(f.close,f.high*a))
        else:
            p=f.close*a
            out[s]=replace(f,close=p,high=max(p,f.high),
                     weeks=f.weeks[:-1]+(p,) if f.weekly else f.weeks,
                     months=f.months[:-1]+(p,) if f.monthly else f.months)
    return out


def path(k,fs,nav,days,initial,pay,opts):
    if k in BASE:
        w=BASE[k]
        return simulate(nav,days,initial,w,pay,resets(days,w) if k in MIX else [],
                        **{a:b for a,b in opts.items() if a in ('lag','restricted','deposits_first')})
    return replay(k,fs,nav,days,initial,pay,**opts)


def trades(r,nav):
    last=None
    out=[]
    for x in r['daily']:
        if 'shares' not in x: continue
        d=x['day']
        def shares(z):
            return sum(b.get(C,0) for b in z['shares'].values())
        delta=0 if not last else (shares(x)-shares(last))*nav[d][C]-x['flow']*x['route'].get(C,0)/100
        for a in x['requests']:
            if 'request' not in a: continue
            o=a['request']
            assert o['known'][:10]<d and d!='2006-11-10'
            e=next((e for e in r['events'] if e['requested']==o['at']),{})
            out.append(dict(signal=o['known'],request=o['at'],post=a['post'],kind=o['kind'],
                            reason=r.get('reasons',{}).get((o['at'],o['kind']),o['kind']),
                            C_target=o['weights'].get(C,0),status=e.get('status',a['status']),signed_C=0))
        if last and abs(delta)>D('1e-10'):
            row=next(v for v in out if v['post']==d and v['kind']=='allocate')
            row['signed_C']=round(float(delta),4)
        last=x
    return out


def csvout(path,rows):
    with path.open('w') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def boot(L,U,out):
    x=U['B80']**2-U['P1']**2
    y=12*(L['BR3']-L['B80'])
    z=12*(L['P3']-L['B80-flow'])
    res={}
    for b in (12,6,24):
        a=ev.bootstrap(np.array([x,y,z,12*(L['P1']-L['B80'])]).T,b,out/str(b))
        p=np.array(a['p']+[1,1])
        j=p.argsort()
        h=np.ones(5)
        h[j]=np.minimum(1,np.maximum.accumulate(p[j]*np.arange(5,0,-1)))
        res[b]=dict(effect=a['mean'][:3],raw=p.tolist(),holm=h.tolist(),ci=[v[:3] for v in a['ci']])
    return res


def run(folder,config,out):
    assert not out.resolve().is_relative_to(REPO)
    out.mkdir()
    nav,xs=intake(folder)
    days=list(nav)
    ends=[s for i,s in enumerate(days) if i==len(days)-1 or s[:7]!=days[i+1][:7]]
    fs=tape(xs)
    def cash(**kw):
        return payroll('2006-01-01',STOP,days,config['basic_pay_annual_usd'],rate=config['base_employee_pct'],**kw)
    pay=cash()
    initial=D(config['initial_usd'])
    base={}
    alltr=[]
    monthly=[]
    metrics=[]
    stress=[]
    scores={}
    for mode,pays in [('base',pay),('none',[])]:
        results={k:path(k,fs,nav,days,initial,pays,{}) for k in arms}
        compare(results.values())
        logs,depths={},{}
        for k,r in results.items():
            logs[k],depths[k]=ev.monthly(r,ends)
            tr=trades(r,nav)
            alltr.extend(dict(mode=mode,arm=k,**v) for v in tr)
            if mode=='base':base[k]=tr
        for k,r in results.items():
            args=(r,ends,nav,logs['B100'],logs['BG'])
            m=ev.metrics(*args)
            red=logs['B100']<0
            data={x:v for x,v in m.items() if x not in ('spells','rebound_months','real','cost_overlay')}
            data.update(gains=float(r['gains']),automatic=float(r['automatic']),employee=float(r['employee']),
                        receivable=float(r['receivable']),down_capture=logs[k][red].sum()/logs['B100'][red].sum(),
                        **{f'cost{b}':ev.metrics(*args,bps=b)['cost_overlay'] for b in (5,10)})
            if k=='BL':
                data['c_weight']=data['g_fraction']=None
            metrics.append(dict(mode=mode,arm=k,**data))
            for x in r['daily']:
                if x['day'] in ends and 'unit' in x:
                    monthly.append(dict(mode=mode,arm=k,date=x['day'],wealth=float(x['balance']),unit=float(x['unit'])))
        scores[mode]=boot(logs,depths,out/mode)
        if mode=='base':
            csvout(out/'pay.csv',pay)
            keep=results
    for name,rows in [('metrics',metrics),('orders',alltr),('monthly',monthly)]:
        csvout(out/(name+'.csv'),rows)
    (out/'stats.json').write_text(json.dumps(scores,indent=2))
    print('main complete',flush=True)
    variants={'lag1':{'lag':1},'lag2':{'lag':2},'lag3':{'lag':3},'publication':{},'aged':{'aged':True},
              'mail':{'restricted':True},'miss':{'miss':'first'},'reverse':{'deposits_first':True},
              'friday':{},'pay1':{},'pay3':{},'alternate':{},'missing':{},'correction':{}}
    for key in ['peak','close']:
        for bp in [-5,-1,1,5]:
            variants[key+str(bp)]={}
    for case,opts in variants.items():
        print(case,flush=True)
        use=fs
        pays=pay
        if case=='publication':
            use={b:replace(fs[a],day=b) for a,b in zip(fs,list(fs)[1:])}
        if case in ('alternate','missing','correction'):use=tape(xs,case)
        if case.startswith(('peak','close')):
            key='peak' if case.startswith('peak') else 'close'
            use=shock(fs,key,int(case[len(key):]))
        if case=='friday':pays=cash(anchor='2011-01-14')
        if case.startswith('pay'):pays=cash(delay=int(case[-1]))
        for k in active:
            r=path(k,use,nav,days,initial,pays,opts)
            ref=path(control[k],use,nav,days,initial,pays,opts)
            compare([r,ref])
            tr=trades(r,nav)
            def ids(t):
                return {(a['request'],a['kind'],a['C_target']) for a in t}
            changes=sorted(ids(base[k])^ids(tr))
            stress.append(dict(case=case,arm=k,balance=r['balance'],delta=r['balance']-ref['balance'],
                    switches=sum(abs(v['signed_C']) for v in tr),requests=len(tr),changes=len(changes),
                    first=changes[0][0] if changes else '',sales=sum(v['reason']=='deploy' and v['signed_C']<0 for v in tr)))
    csvout(out/'stress.csv',stress)
    print('stress complete',flush=True)
    rolling=[]
    for h in [12,36,60]:
        for j in range(61-h):
            a,b=ends[j],ends[j+h]
            ds=[s for s in days if a<=s<=b]
            ps=[p for p in pay if a<p['pay']<=b]
            rs={k:path(k,fs,nav,ds,initial,ps,{}) for k in arms} if j or h!=60 else keep
            compare(rs.values())
            rolling.append(dict(start=a,end=b,months=h,**{k:r['balance'] for k,r in rs.items()}))
        csvout(out/'rolling.csv',rolling)
        print('done',h,flush=True)

if __name__=='__main__':
    run(Path(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3]))
