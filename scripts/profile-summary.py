import json
from pathlib import Path
import re
from statistics import median

root=Path('local/stream')
def measure(label):
    log=(root/(label+'.log')).read_text()
    rows=json.loads((root/(label+'.json')).read_text())
    count={'sustained-burst':8,'sustained-steady':24}.get(label,4)
    assert len(rows)==count and log.count('56 per token')==count
    three=label.endswith('-three')
    five=label.endswith('-five')
    assert ('ring 3 x 1152 KiB' if three else 'ring 5 x ' if five else 'ring 4 x 832 KiB') in log
    if label.startswith(('r','f')):
        assert log.count(('700' if three else '1092' if five else '840')+' chunks, 633.0 MiB')==count
    fields={'prefill_step_ms':r'prefill last HMX prefill step .*?, ([\d.]+) ms',
            'hmx_ms':r'hmx=([\d.]+)','unpack_wait_ms':r'dequant wait=([\d.]+)',
            'prefill_mat_ms':r'prefill last .*? mat=([\d.]+)',
            'prefill_dma_ms':r'prefill last .*?dma wait=([\d.]+)',
            'decode_mat_ms':r'last token DSP phases .*? mat=([\d.]+)',
            'decode_dma_ms':r'last token DSP phases .*?dma wait=([\d.]+)',
            'decode_attn_ms':r'last token DSP phases .*?attn=([\d.]+)',
            'dsp_wait_ms':r'DSP waits for CPU partials ([\d.]+)',
            'sync_jobs_ms':r'DSP export\+add jobs ([\d.]+)',
            'cpu_wait_ms':r'CPU waits for exports ([\d.]+)',
            'lm_head_ms':r'Decode LM head +: ([\d.]+)'}
    for phase,prefix,names in [
        ('prefill','prefill last',['norm','pack','attn','swiglu','out']),
        ('decode','last token DSP phases',['norm','quant','swiglu','hvx'])]:
        for name in names:
            fields[phase+'_'+name+'_ms']=prefix+r'.*? '+name+r'=([\d.]+)'
    for name,pattern in fields.items():
        values=list(map(float,re.findall(pattern,log)))
        assert len(values)==count,(label,name,values)
        for row,x in zip(rows,values): row[name]=x
    return dict(label=label,peak_c=float(re.search(r'Sampled peak ([\d.]+)',log)[1]),
                median=median(r['tok_s'] for r in rows),samples=rows)

runs=[measure(p.stem) for p in sorted(root.glob('[abc]-*.ok'))]
for name in ['mixed','prime','six','wake','small','large']:
    subset=[r for r in runs if r['label'].endswith('-'+name)]
    if not subset: continue
    print(name,[round(r['median'],2) for r in subset])
    if name=='mixed':
        rows=[s for r in subset for s in r['samples']]
        print({k:round(median(s[k] for s in rows),4) for k in rows[0] if k.endswith('_ms')})
Path('results/stream.json').write_text(json.dumps(runs,indent=2,allow_nan=False)+'\n')
for name in ['burst','steady']:
    if not (root/f'sustained-{name}.ok').is_file(): continue
    burst=measure('sustained-'+name)
    burst['aggregate_tok_s']=len(burst["samples"])*64000/sum(r['decode_ms'] for r in burst['samples'])
    burst['with_prefill_tok_s']=len(burst["samples"])*64000/sum(r['decode_ms']+r['prefill_ms'] for r in burst['samples'])
    Path(f'results/{name}.json').write_text(json.dumps(burst,indent=2,allow_nan=False)+'\n')
for pattern,variant in [('r','three'),('f','five')]:
    pairs=[measure(p.stem) for p in sorted(root.glob(pattern+'[123]-*.ok'))]
    if len(pairs)==6:
        for mode in ('mixed',variant):
            group=[r for r in pairs if r['label'].endswith(mode)]
            assert len(group)==3
            print(mode,[round(r['median'],3) for r in group],
                  {k:median(v[k] for r in group for v in r['samples'])
                   for k in ('decode_dma_ms','decode_mat_ms','dsp_wait_ms','tok_s')})
        Path('results/ring-pairs.json' if variant=='three' else 'results/five-pairs.json').write_text(json.dumps(pairs,indent=2,allow_nan=False)+'\n')
