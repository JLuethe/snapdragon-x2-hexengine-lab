"""Replay automatic dispatch decisions with two calibration rows and one test row."""
import csv
import math
from pathlib import Path
import sys

values={}
with Path('results/natural-projection.csv').open() as f:
    for r in csv.DictReader(f):
        key=int(r['block']),int(r['prefix']),int(r['row'])
        data={k:float(r[k]) for k in ('q8','staged','fp32')}
        if key in values or not all(math.isfinite(x) and x>=0 for x in data.values()):
            raise ValueError(r)
        values[key]=data
blocks=range(28)
if set(values)!={(b,6,i) for b in blocks for i in range(3)}|{(0,p,i) for p in range(1,6) for i in range(3)}:
    raise ValueError('incomplete projections')
def train(b,k):
    return sum(values[b,6,i][k] for i in (0,1))
def choose(b):
    return min(('staged','q8'),key=lambda k:train(b,k))
order=sorted(blocks,key=lambda b:train(b,'fp32')-train(b,choose(b)))
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('policy q8_blocks fp32_blocks held_out_sum_nmse'.split())
for policy,cap in [('q8',0),('staged',0),('auto',0),('selective',4),('full',28)]:
    plan={b:(policy if policy in ('q8','staged') else 'fp32' if b in order[:cap] else choose(b)) for b in blocks}
    ids=lambda k:' '.join(str(b) for b in blocks if plan[b]==k)
    out.writerow([policy,ids('q8'),ids('fp32'),sum(values[b,6,2][plan[b]] for b in blocks)])
