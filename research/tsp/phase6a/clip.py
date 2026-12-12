"""Standalone export boundary. Only eligible date/code pairs leave this process."""
from subprocess import check_output
import json
import re
from datetime import date

path = 'spx-turning-points.js'
base = '0474768d80049f29889cc21168004e9fe14ee3f2'


def git(*args):
    return check_output(['git', *args], text=True)


if __name__ == '__main__':
    if git('rev-parse','--is-shallow-repository').strip() != 'false':
        raise ValueError('complete history required')
    result = []
    for line in git('log','--reverse','--format=%H %cI',base,'--',':/'+path).splitlines():
        sha, when = line.split()
        src = git('show',sha+':'+path)
        rows = []
        for d,c in re.findall(r'\["(\d{4}-\d\d-\d\d)",\s*"(\w+)"\]',src):
            if d <= '2010-12-31':
                rows.append([date.fromisoformat(d).isoformat(),c])
        result.append(dict(commit=sha, committed=when, rows=rows))
    if [r['commit'][:7] for r in result] != ['a7c612d','b269819','690ef7d']:
        raise ValueError('unexpected history')
    print(json.dumps(result))
