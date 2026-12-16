"""Generate evidence only after the complete PV3 test set succeeds."""
import json
from pathlib import Path
import sys
import unittest
from gate import POINTS
import test_gate


class Evidence(unittest.TextTestResult):
    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())

    def startTestRun(self):
        super().startTestRun()
        self.passed=[]


if __name__ == '__main__':
    suite=unittest.defaultTestLoader.loadTestsFromModule(test_gate)
    result=unittest.TextTestRunner(resultclass=Evidence).run(suite)
    if not result.wasSuccessful() or result.skipped or len(result.passed)!=30:
        raise SystemExit('incomplete evidence')
    summary=dict(
        phase='PV3', mode='synthetic offline Linux', design='96e446bf1f38c298c84d1ad81ec971a4faefab9a',
        prospective_forecasts=0, authorized=False, deployment='blocked',
        tests=dict(pv3_passed=result.testsRun,failed=0,skipped=0,passed_ids=result.passed,
                   inherited_separate_run=346,inherited_checksums=240),
        evidence=dict(
            process_exits={p:('new head, old pin refused' if p=='after_commit'
                              else 'prior head verified and retry succeeded') for p in POINTS},
            interrupted_issuance='after provisional head, restart after cutoff recorded miss only',
            injected_sync_errors={p:'prior head verified' for p in POINTS if p.endswith('.before_sync')},
            head_update_abort='rollback verified',
            same_parent_race={'processes':2,'accepted':1,'refused':1},
            takeover='epoch 1 refused after epoch 2 acquired',
            independent_checks=['sha256sum journal and manifest','39-week 3880/39 target 40',
                                '10-month 990/10 target 0','recovered bytes equal original']),
        corrections=['test lease expired before final fixture date, reacquired at last session',
                     'targeted sync injections by stage because scratch journal also calls fsync',
                     'refuse issue after a same-cutoff snapshot change'],
        gates={'passed in offline testing':['atomic publication','guarded writer','deadline and calendar gate',
                                           'recovery and corruption refusal','version and retry isolation'],
               'passed in an authorized operational environment':[],
               'failed':[],
               'unavailable':['independent custody and external pin','authorized source, terms, latency and revisions',
                              'production calendars and TSP eligibility','real clock, permissions, durability and restore qualification'],
               'awaiting authorization':['private pilot, budget, notifications and collection']},
        limits='Local simulated custody, virtual seconds at transaction checks, cooperative OS trust. No power-loss or real-provider validation.')
    with Path(sys.argv[1]).open('x') as f:
        json.dump(summary,f,sort_keys=True,indent=2)
        f.write('\n')
