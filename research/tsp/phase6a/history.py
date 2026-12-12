"""Read only physically clipped label metadata. No target lookup."""
from collections import Counter
from datetime import date
import json
import sys
from timing import DAY, RULES, WINDOWS

END = date(2010,12,31)


def summarize(records, export=None):
    first, versions, prior = {}, [], {}
    for record in records:
        rows = record['rows']
        current = {}
        for d,c in rows:
            if date.fromisoformat(d) > END or c not in WINDOWS:
                raise ValueError('outside clip or invalid class')
            current[d] = c
            first.setdefault((d,c), record['commit'][:7])
        versions.append(dict(commit=record['commit'], committed=record['committed'],
                             rows=len(rows), duplicate_dates=len(rows)-len(current),
                             removed=len(prior.keys()-current.keys()),
                             changed=sum(prior[d]!=current[d] for d in prior.keys() & current.keys())))
        prior = current
    if export is not None:
        for d,c in current.items():
            for i,(k,_,lo,hi) in enumerate(RULES,1):
                if c != k:
                    continue
                anchor = date.fromisoformat(d)
                print(json.dumps(dict(namespace='HUMAN', anchor=d, code=c, rule=i,
                      first_seen_commit=first[d,c], version=records[-1]['commit'],
                      objective_confirmation=None, human_annotation=None, receipt=None,
                      forecast=None, submission=None, posting=None,
                      start=str(anchor+lo*DAY), end=str(anchor+hi*DAY),
                      censored=anchor+hi*DAY > END)), file=export)
    counts = Counter(current.values())
    windows = []
    for i,(code,dest,l,h) in enumerate(RULES,1):
        edge = sum(date.fromisoformat(d)+h*DAY > END for d,c in current.items() if c==code)
        windows.append(dict(rule=i, anchor=code, target=dest, start=l, end=h,
                            anchors=counts[code], verified=0, unknown=counts[code],
                            right_censored=edge, full=None, partial=None, expired=None,
                            sessions=None, slots=None))
    return dict(namespace='HUMAN', cutoff=str(END), versions=versions,
                first_source_appearance=dict(Counter(first[p] for p in current.items())),
                bounds=[min(current),max(current)], counts=dict(counts), windows=windows)


if __name__ == '__main__':
    print(json.dumps(summarize(json.load(sys.stdin), sys.stderr if sys.argv[1:] == ["--events"] else None),indent=2))
