"""Distinguish the first visible stall from the first rolling threshold crossing."""
import json
from pathlib import Path
import sys

samples=[json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines()]
for scope in samples[0]['psi']:
    events=[]
    for s in samples:
        if scope not in s['psi']:
            continue
        fields=dict(x.split('=') for x in s['psi'][scope].splitlines()[0].split()[1:])
        events.append((round((s['monotonic_ns']-samples[0]['monotonic_ns'])/1e6,2),
                       int(fields['total']),float(fields['avg10'])))
    print(scope, next((t for t,v,p in events if v>events[0][1]),None),
          next((t for t,v,p in events if p>=10),None),events[-1][1]-events[0][1])
