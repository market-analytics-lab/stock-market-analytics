"""Independent reproduction using pandas calendar aggregation and return-segment accounting."""
from intake import load
import pandas as pd
import numpy as np
from pathlib import Path
import sys,json

def audit(path,out):
    days,tape,_,_,_=load(path)
    f=pd.DataFrame(tape,index=pd.to_datetime(days),columns=['e','b'])
    index=(1+f).cumprod()
    base=pd.read_csv(out/'results.csv').query("case=='base'").set_index('arm')
    ledger=pd.read_csv(out/'episodes.csv')
    curves=pd.read_csv(out/'curves.csv')
    assert len(curves)==769
    for k,w in zip(['Equity','Bills','B80','B60','B50','X-B10','X-F39'],[1,0,.8,.6,.5,.8,.8]):
        n=39 if k=='X-F39' else 10
        p=index.e
        marks=p.groupby(p.index.to_period('W-SUN' if n==39 else 'M')).tail(1)
        avg=marks.rolling(n).mean()
        target=(marks>=avg)*.6+.4 if n==39 else (marks>avg).astype(float)
        changes={}
        seen=set()
        announced=None
        for dt,y in target.loc['1947':].items():
            if k.startswith('X'):
                if y==announced and not(n==39 and dt.month==1 and dt.year not in seen):continue
                if dt.month==1:seen.add(dt.year)
                announced=y
            elif w in (0,1) or dt.month!=12:continue
            else:y=w
            j=index.index.get_loc(dt)+1
            if j<len(index):changes[j]=y
        start=index.index.get_loc('1946-12-31')
        wealth=[1.]
        scale=1.
        prior=start
        for j in list(changes)+[len(days)-1]:
            x=index.values[prior+1:j+1]/index.values[prior]
            wealth.extend(scale*(w*x[:,0]+(1-w)*x[:,1]))
            scale=wealth[-1]
            w=changes.get(j,w)
            prior=j
        s=pd.Series(wealth,index=index.index[start:])
        unit=s.groupby(s.index.to_period('M')).last()
        np.testing.assert_allclose(unit,curves[k],rtol=1e-11)
        assert abs((1-s/s.cummax()).max()-base.loc[k,'max_dd'])<1e-11
        assert abs(np.sqrt(((1-unit/unit.cummax())**2).iloc[1:].mean())-base.loc[k,'rms_depth'])<1e-11
        if k.startswith('X'):
            entries=[]
            last=1
            for j,r in changes.items():
                if last==1 and r<1:entries.append(str(days[j]))
                last=r
            assert entries==list(ledger[ledger.arm==k].exit)
    print('Independent base calendar, all monthly values, seven daily maxima and RMS depths, all exits matched.')

if __name__=='__main__':audit(Path(sys.argv[1]),Path(sys.argv[2]))
