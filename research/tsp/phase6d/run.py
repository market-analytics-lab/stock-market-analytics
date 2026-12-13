import json
from pathlib import Path
import sys
from study import load,study

if __name__=='__main__':
    nav,fs,coverage=load(*map(Path,sys.argv[1:]))
    print(json.dumps(dict(coverage=coverage,**study(nav,fs)),default=lambda d:round(float(d),10),indent=2))
