"""Write fresh offline evidence and recovery fixtures. Run from pv2."""
import unittest,sys,json
from pathlib import Path
import test_pv2
from reliability import *
from demo import DAYS,data
class Report(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.passed=[]
    def addSuccess(self,t):self.passed.append(t.id())
out=Path(sys.argv[1])
out.mkdir()
report=Report()
unittest.defaultTestLoader.loadTestsFromModule(test_pv2).run(report)
summary=dict(mode='synthetic',passed=report.passed,errors=[str(t) for t,e in report.errors+report.failures],
             operational=False,genuine_forecasts=0)
if report.wasSuccessful():
    s=out/'custodian';s.mkdir()
    f=out/'interrupted.jsonl'
    pin=None
    for i,d in enumerate(DAYS[:2]):
        j=Journal(f,DAYS)
        j.receive(d,stamp(d,17),data(i))
        j.close()
        pin=checkpoint(f,s,pin)
    (out/'simulated_external_pin.txt').write_text(pin+'\n')
    with f.open('ab') as h:h.write(b'{"partial":')
    summary['recovery']=recover(f,s,pin,out/'recovered.jsonl')
    summary['pin']=pin
    j=Journal(out/'attempts.jsonl',DAYS)
    d=DAYS[223]
    ingest(j,d,stamp(d,17),b'','initial','timeout')
    issue(j,223,'P1',stamp(d,20,1))
    ingest(j,d,stamp(d,21),raw(dict(date=str(d),spx=80,bill=2,equity=3)))
    j.close()
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(report.testsRun,len(report.passed),summary['errors'])
if not report.wasSuccessful():
    print(report.errors,report.failures)
    sys.exit(1)
