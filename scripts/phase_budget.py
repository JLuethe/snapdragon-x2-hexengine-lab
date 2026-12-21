"""Reconcile measured phases without adding overlapping CPU and DSP clocks."""
import csv
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys


def analyze(root):
    for file,prefix,variant in [('ring-pairs','r','three'),('five-pairs','f','five')]:
        records=json.loads((root/(file+'.json')).read_text())
        groups={r['label']:r['samples'] for r in records}
        if len(records)!=6 or len(groups)!=6:
            raise ValueError('invalid session set')
        for i in range(1,4):
            a,b=(groups[f'{prefix}{i}-{mode}'] for mode in ('mixed',variant))
            if len(a)!=4 or len(b)!=4 or len({r['case'] for r in a})!=4:
                raise ValueError('incomplete session')
            for x,y in zip(a,b):
                if x['case']!=y['case'] or x['id']!=y['id']:
                    raise ValueError('prompt order')
                for sample in (x,y):
                    if (sample['prompt_tokens'],sample['generated_tokens'],sample['finish_reason'])!=(128,64,'length'):
                        raise ValueError('unexpected length')
                    if any(not isfinite(v) or v<0 for k,v in sample.items() if k.endswith('_ms')):
                        raise ValueError('invalid interval')
                    if abs(sample['decode_ms']*sample['tok_s']-64000)>1:
                        raise ValueError('inconsistent rates')
                dma,hvx,mat,rate=[y[k]-x[k] for k in ('decode_dma_ms','decode_hvx_ms','decode_mat_ms','tok_s')]
                step=x['prefill_step_ms']
                token=x['decode_ms']/64
                sync=x['sync_jobs_ms']+x['dsp_wait_ms']
                if not (0<sync<token and 0<x['hmx_ms']<x['prefill_mat_ms']<step):
                    raise ValueError('overlapping or missing phase')
                yield [variant,i,x['case'],100*x['hmx_ms']/step,100*x['unpack_wait_ms']/step,
                       100*x['prefill_dma_ms']/step,100*sync/token,100*sync/(token-sync),
                       dma,hvx,mat,mat-dma-hvx,rate]


if __name__=='__main__':
    rows=list(analyze(Path('results')))
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('variant pair prompt baseline_hmx_pct unpack_wait_pct prefill_dma_pct sync_pct ideal_sync_gain_pct dma_delta_ms hvx_delta_ms mat_delta_ms residual_delta_ms decode_delta_tok_s'.split())
    out.writerows(rows)
    for variant in ('three','five'):
        print(variant,[round(median(r[j] for r in rows if r[0]==variant),4) for j in range(3,13)],file=sys.stderr)
