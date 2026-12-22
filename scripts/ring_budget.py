"""Capacity-only screen for observed VTCM DMA extents. No device dispatch."""
import csv
from pathlib import Path
import sys

with Path('results/live-ring.csv').open() as f:
    rows=list(csv.DictReader(f))
if len(rows)!=12 or {int(r['sequence']) for r in rows}!=set(range(1,13)):
    raise ValueError('incomplete trace')
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('prefill observed_slots grant ring_start slot_bytes slots required_end remaining fits'.split())
for phase in (0,1):
    group=[r for r in rows if int(r['prefill'])==phase]
    (count,grant,ring,slot),={tuple(int(r[k]) for k in ('count','grant','ring','slot')) for r in group}
    maximum=max(int(r[f'slot{i}']) for r in group for i in range(4))
    if not 0<maximum<=slot:
        raise ValueError('invalid extent')
    for stride in sorted({slot,((maximum+4095)//4096)*4096}):
        for n in (2,3,4):
            end=ring+n*stride
            out.writerow([phase,count,grant,ring,stride,n,end,grant-end,int(end<=grant)])
