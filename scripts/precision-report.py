"""Summarize paired per-vector and block-level differences without pooling dimensions."""
import csv,statistics
from pathlib import Path
data=Path('results')
rows=list(csv.DictReader((data/'accumulation.csv').open()))
assert len(rows)==48
for q in [0,1]:
    for gate,down in [(0,0),(1,0),(0,1),(1,1)]:
        group=[r for r in rows if [int(r[k]) for k in ['quantized','low_gate_up','low_down']]==[q,gate,down]]
        assert len(group)==6
        print(q,gate,down,*[round(statistics.median(float(r[k]) for r in group),5)
              for k in ['vs_fp32','vs_same_quant_fp32','vs_observed']])
rows=list(csv.DictReader((data/'kv-replay.csv').open()))
assert len(rows)==12
print('KV median NMSE',*[statistics.median(float(r[k]) for r in rows) for k in ('nmse_q8','nmse_f16')])
print('KV improved',sum(float(r['nmse_f16'])<float(r['nmse_q8']) for r in rows))
