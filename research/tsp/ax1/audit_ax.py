"""Second path using pandas session groups, raw return products and Newton fits."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit
from intake import load

def close(x,y):
    np.testing.assert_allclose(x,y,rtol=1e-9,atol=1e-11)

def verify(folder,out):
    dates,ciz,fiz,_,_=load(folder)
    calendar=pd.DatetimeIndex(dates)
    assert calendar.max()==pd.Timestamp('2010-12-31')
    loc={str(t):i for i,t in enumerate(dates)}
    events=pd.read_csv(out/'events.csv')
    summary=pd.read_csv(out/'results.csv')
    expected=pd.read_csv(folder/'out/episodes.csv')
    grid=pd.Series(np.arange(len(calendar)),index=calendar)
    weeks=grid.groupby(calendar.to_period('W-SUN')).last().values
    months=grid.groupby(calendar.to_period('M')).last().values
    for (case,k),frame in events.groupby(['case','arm']):
        gross=1+(fiz if case=='FIZ' else ciz)
        price=gross[:,0].cumprod()
        lag=int(case[-1]) if case.startswith('lag') else 0
        if case=='base':
            for col in ['signal','exit','restore']:
                assert frame[col].tolist()==expected[expected.arm==k][col].tolist()
        spans=[]
        for q in frame.itertuples():
            s,i,z=map(loc.get,[q.signal,q.exit,q.restore])
            assert i-s==1+lag
            stop=i+63
            if k=='X-F39':
                j=weeks[weeks>i][0]
                if j<z:
                    a=j+1+lag
                    assert a==loc[q.review_fill] and j==loc[q.review]
                    stop=a+63
                    floor=min(price[s:j+1])
                    close(np.log(price[j])-np.log(floor),q.rebound)
                    assert bool(q.breach)==any(price[j+1:stop+1]<floor)
                    assert q.immediate==(z<=a)
                    v=price[weeks[weeks<=j][-39:]]
                    m=price[months[months<j][-13:]]
                    close([price[j]/max(price[:j+1])-1,np.log(m[-1]/m[0]),
                           np.std(np.log(gross[j-20:j+1,0]),ddof=1)*np.sqrt(252),
                           m[-1]>m[-10:].mean(),v[-1]>=v.mean()],
                          [q.drawdown,q.momentum,q.volatility,q.above_month,q.above_week])
                else:assert q.review_status=='restored'
            for name in ['exit','review']:
                if name=='review' and pd.isna(q.review):continue
                b=i if name=='exit' else loc[q.review_fill]
                assert loc[getattr(q,name+'_end')]==b+63
                x=gross[b+1:b+64].cumprod(axis=0)
                w=np.r_[1.,x[:,0]]
                draw=max(1-t/max(w[:h+1]) for h,t in enumerate(w))
                close([x[-1,0]-x[-1,1],1-min(w),draw],
                      [getattr(q,name+'_'+f) for f in ('excess','loss','max_dd')])
            if spans and i<=spans[-1][1]:spans[-1][1]=max(stop,spans[-1][1])
            else:spans.append([i,stop])
            assert q.group==len(spans)
            if case=='base':
                weight=.4 if k=='X-F39' else 0.
                jan=[u+1 for u in weeks if dates[u].month==1 and dates[u-1].year<=dates[u].year
                     and dates[u].year!=dates[weeks[np.searchsorted(weeks,u)-1]].year and i<u+1<z] if weight else []
                pts=[i]+jan+[z]
                held=np.prod([gross[b+1:e+1].prod(axis=0)@[weight,1-weight] for b,e in zip(pts,pts[1:])])
                close(held-1,q.fixed_return)
                close(q.avoided_log-q.missed_log+q.flat_log,q.active_log)
        assert len(spans)==summary[(summary.case==case)&(summary.arm==k)].iloc[0].clusters
    f=events.query("case=='base' and arm=='X-F39' and beat==beat")
    scored=f.dropna(subset=['AX1'])
    stats=json.loads((out/'inference.json').read_text())
    for k in ['B0','B1','AX1']:
        close(((scored.beat-scored[k])**2).mean(),stats['scores'][k]['brier'])
    for yr,panel in scored.groupby(scored.review.str[:4]):
        train=f[f.review_end<yr+'-01-01']
        y=train.beat.values
        assert min(sum(y),len(y)-sum(y))>=20
        close(panel.B0,np.repeat(y.mean(),len(panel)))
        for name in ['B1','AX1']:
            cols=['drawdown','momentum','volatility','above_month','above_week']+(['rebound'] if name=='AX1' else [])
            x=train[cols].values
            sd=x.std(0);sd[sd<1e-12]=1
            def transform(a):return np.column_stack([np.ones(len(a)),(a-x.mean(0))/sd])
            t=transform(x)
            beta=np.zeros(t.shape[1])
            pen=np.diag([0]+[.2]*len(cols))
            for _ in range(15):
                p=expit(t@beta)
                beta-=np.linalg.solve((t.T*(p*(1-p)))@t/len(t)+pen,t.T@(p-y)/len(t)+pen@beta)
            np.testing.assert_allclose(expit(transform(panel[cols].values)@beta),panel[name],atol=1e-6)
    print(len(events),'spells;',len(scored),'forecast triples verified')
if __name__=='__main__':verify(Path(sys.argv[1]),Path(sys.argv[2]))
