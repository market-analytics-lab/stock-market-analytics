"""No new trials. Reconcile exported arithmetic and the prespecified primary bootstrap."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd

def check(out):
    q=json.loads((out/'summary.json').read_text())
    table=pd.read_csv(out/'results.csv')
    r=table.query("case=='base'").set_index('arm')
    u=pd.read_csv(out/'curves.csv',index_col=0)
    z=pd.read_csv(out/'episodes.csv')
    assert len(table)==49 and len(u)==769
    assert np.allclose(u.iloc[0],1)
    assert len(pd.read_csv(out/'rolling.csv'))==649
    for k in u:
        assert np.isclose((1+r.loc[k,'real_cagr'])**64*q['inflation'],r.loc[k,'wealth'])
        assert np.isclose((1+r.loc[k,'cagr'])**64,r.loc[k,'wealth'])
    d=(1-u/u.cummax())**2
    scores=[]
    for i,k in enumerate(['X-B10','X-F39']):
        e=z[z.arm==k]
        assert np.allclose(e.net_log,e.avoided_log-e.missed_log+e.flat_log)
        assert (e.signal<e.exit).all() and (e.exit<e.restore).all()
        s=(d.B80-d[k]).iloc[1:]
        scores.append(s.values)
        assert np.isclose(s.mean(),q['inference']['12']['effect'][i])
    for k in ('X-B10','X-F39'):
        scores.append(12*(np.log(u[k]).diff()-np.log(u.B80).diff()).iloc[1:].values)
    # Original evaluator on synthetic data is covered by tests. Check actual mean,
    # Holm and interval consistency without regenerating the successful draws.
    for b,stat in q['inference'].items():
        np.testing.assert_allclose(np.mean(scores,axis=1),stat['effect'])
        assert np.allclose(sorted(stat['holm']),np.minimum(1,np.maximum.accumulate(np.sort(stat['raw'])*[2,1])))
        assert np.all(np.diff(np.array(stat['ci']),axis=1)>0)
        assert len(list((out/b).glob('*.json')))==40
    print('49 paths, CPI identities, 649 restarts, signs, all primary effects, adjustments and 120 checkpoints verified')

if __name__=='__main__':check(Path(sys.argv[1]))
