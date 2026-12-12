"""No data or scoring. Expand the preregistered one-factor contrasts."""
import csv,sys
from tsp_research.policy import ARMS
from tsp_research.passive import BASE

CENTERS=['B10','P1','P2','P3']
STRESS=['lag1','lag3','reverse','miss','blackout','release','reentry','cost5','cost10',
        'alternate','deposit1','deposit3']
REF={'P1':'B80','P2':'B80','P3':'B80-flow','B10':'B100'}
def rows():
    for flow in ('constant','no_flow'):
        for arm in [*ARMS,*BASE,'L2065','prior_exposure_P1','prior_exposure_P2','prior_exposure_P3']:
            ref=REF.get(arm.split('-')[0],'reference')
            yield flow,arm,'base',ref,('primary' if flow=='constant' and arm in CENTERS[1:] else 'diagnostic')
        for stress in STRESS:
            for arm in CENTERS:
                if flow=='no_flow' and stress in ('alternate','deposit1','deposit3'):
                    continue
                if stress=='reentry' and arm not in ('B10','P1'):
                    continue
                yield flow,arm,stress,REF[arm],'diagnostic'
    for arm in ['S1','S1-15','S1-bill','S1-equal','S1-receipt1','S1-receipt2','staircase','staircase-control']:
        yield 'separate',arm,'accounting','matched savings','deferred'

if __name__=='__main__':
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['id','flow','arm','change','reference','role','historical_status'])
    for i,row in enumerate(rows(),1):
        w.writerow([i,*row,'held' if row[-1]!='deferred' else 'separate'])
