"""Model the pinned VM's decode chunk rounding and slot-size telemetry."""
from pathlib import Path
import json

def chunks(tiles,size,slot):
    tpc=slot//size
    if tpc>=8:
        tpc=tpc//8*8
    assert tpc
    n=(tiles+tpc-1)//tpc
    per=(tiles+n-1)//n
    if per>=8:
        per=min(tpc,(per+7)//8*8)
    return (tiles+per-1)//per

shapes={}
for share in ('0.15625','0.2','0.21875'):
    shapes[share]=[tuple(map(int,r.split()[1:])) for r in Path('local/ring',share+'.log').read_text().splitlines() if r.startswith('tiles ')]
    assert len(shapes[share])==196

def estimate(kib):
    return [sum(chunks(n,b,kib*1024) for n,b in rows) for rows in shapes.values()]
# The runtime sends slot_bytes >> 16. Require agreement with all three traces.
valid=[kib for kib in range(832,896,4) if estimate(kib)==[896,840,826]]
assert valid, 'chunk model does not reproduce hardware'
results={}
for slots in (2,3,4,5,6):
    sizes={((k*4)//(slots*4))*4 for k in valid}
    results[slots]={s:estimate(s) for s in sorted(sizes)}
print(json.dumps(dict(fractions=list(shapes),possible_slot_kib=valid,decode_chunk_counts=results),indent=2))
