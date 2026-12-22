"""Compare stream profiles within round and prompt. Phases can overlap."""
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys

metrics='tok_s prefill_step_ms hmx_ms unpack_wait_ms prefill_dma_ms prefill_norm_ms prefill_attn_ms prefill_swiglu_ms decode_mat_ms decode_dma_ms decode_attn_ms decode_norm_ms decode_hvx_ms decode_quant_ms decode_swiglu_ms dsp_wait_ms cpu_wait_ms sync_jobs_ms lm_head_ms'.split()
samples={}
for run in json.loads(Path('results/stream.json').read_text()):
    r,mode=run['label'].split('-')
    if mode not in ('mixed','small','large'):
        continue
    for row in run['samples']:
        key=r,row['case'],mode
        if key in samples or row['prompt_tokens']!=128 or row['generated_tokens']!=64:
            raise ValueError(key)
        if any(not math.isfinite(row[m]) or row[m]<0 for m in metrics):
            raise ValueError('invalid reading')
        samples[key]=row
cases=sorted({k[1] for k in samples})
if len(samples)!=36 or len(cases)!=4:
    raise ValueError('incomplete matrix')
keys=[(r,c) for r in 'abc' for c in cases]
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('mode metric median median_delta_to_mixed lower_than_mixed higher_than_mixed'.split())
for mode in ('mixed','small','large'):
    for metric in metrics:
        values=[samples[r,c,mode][metric] for r,c in keys]
        diff=[samples[r,c,mode][metric]-samples[r,c,'mixed'][metric] for r,c in keys]
        out.writerow([mode,metric,round(median(values),6),round(median(diff),6),
                      sum(d<0 for d in diff),sum(d>0 for d in diff)])
