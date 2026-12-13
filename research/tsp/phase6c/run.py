from pathlib import Path
import hashlib
import json
import subprocess
import sys
import calendar
import csv
from datetime import date
import numpy as np
from model import read,completed,prepare,forecast,comparisons,conventional,START,NATIVE,MODERN
from stats import panel,compare,adjust,ranks,calls
from scipy.special import logit


def verify(d,p,x,labels,y,r,b):
    data=json.dumps([(str(t),float(v)) for t,v in zip(d,p)])
    obj=json.loads(subprocess.check_output(['node','oracle.cjs'],input=data.encode()))
    truth=obj['predictionRows']
    a=np.array(obj['allFeatures'][26:])
    np.testing.assert_allclose(a,x[26:],atol=1e-10,rtol=0)
    np.testing.assert_array_equal(obj['pivots'][26:-12],labels[26:-12])
    np.testing.assert_array_equal(obj['targets'][:-15],y[:-15])
    assert [row['date'] for row in truth]==list(map(str,d[START:-15]))
    for key,values in [('probabilities',r),('baseline',b)]:
        other=np.array([row[key] for row in truth])
        np.testing.assert_allclose(other,values[START:],atol=1e-10,rtol=0)
    return dict(feature_max=float(abs(a-x[26:]).max()),origins=len(truth),
                forecast_max=float(abs(np.array([row['probabilities'] for row in truth])-r[START:]).max()))


def stamp(t):
    return str(t.replace(day=calendar.monthrange(t.year,t.month)[1]))+' 20:00 America/New_York'


def main(monthly,daily,out):
    out.mkdir(exist_ok=False)
    d,p=completed(*read(monthly),date(2010,12,1))
    control=conventional(d,*read(daily))
    x,labels,y=prepare(p)
    r,b=forecast(x,y,False)
    parity=verify(d,p,x,labels,y,r,b)
    u=forecast(x,y,True)[0][:,3]
    t=y[:len(u),3]
    pred,folds=comparisons(p,t,u,control)
    cuts=ranks(u,START)
    data=dict(hashes=[hashlib.sha256(v.read_bytes()).hexdigest() for v in [monthly,daily]],
              parity=parity,folds=folds,replica={},panels={},ranks={})
    for name,i,j in [('early',START,NATIVE),('native',NATIVE,len(t))]:
        bs=((r[i:j]-y[i:j])**2).mean(0)
        data['replica'][name]=dict(n=j-i,positive=y[i:j].sum(0).tolist(),bs=bs.tolist(),
                    skill=(1-bs/((b[i:j]-y[i:j])**2).mean(0)).tolist(),
                    strict_max_change=abs(u[i:j]-r[i:j,3]).max())
    for name,idx in [('long',np.arange(START,len(t))),('early',np.arange(START,NATIVE)),
                     ('native',np.arange(NATIVE,len(t))),('daily',np.flatnonzero(np.isfinite(pred['B1']))),
                     ('calibration',np.flatnonzero(np.isfinite(pred['K'])))]:
        data['panels'][name]=panel(t,pred,idx)
        if len(idx) and name in ('long','early','native'):
            data['ranks'][name]=calls(idx[idx>=START+120],t,u,cuts,labels[:,3])
    data['tests']=[compare(t,pred,a,z) for a,z in [('pairedM','MU'),('B0','U'),('U','K'),
                                                   ('D','U'),('B1','U'),('B1','K')]]
    adjust(data['tests'])
    depth=p[:len(u)]/np.maximum.accumulate(p[:len(u)])-1
    data['correlation']=np.corrcoef(depth[START:],logit(u[START:]))[0,1]
    with (out/'ledger.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['origin','target_start','target_end','publication','y','cut',*pred])
        for i in range(START,len(t)):
            w.writerow([stamp(d[i]),d[i+1],d[i+3],stamp(d[i+15]),int(t[i]),cuts.get(i),
                        *[v[i] if np.isfinite(v[i]) else None for v in pred.values()]])
    (out/'results.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
