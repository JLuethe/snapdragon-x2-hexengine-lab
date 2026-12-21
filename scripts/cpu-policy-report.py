"""Check pinned CPU cohorts and summarize short, matched utilization limits."""
from pathlib import Path
import json,re,csv,statistics,sys
root=Path('local/policy')
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow('threads cap reverse pp128 tg32 peak_c elapsed_s'.split())
for t in (2,4):
    for cap in (250,340,420):
        for reverse in (0,1):
            label=f'{t}-{cap}'+('-reverse' if reverse else '')
            a,b=json.loads((root/(label+'.json')).read_text())
            assert (a['n_prompt'],a['n_gen'],b['n_prompt'],b['n_gen'])==(128,0,0,32)
            for r in (a,b):
                assert r['build_commit']=='59b7165' and r['n_threads']==t and r['repack']
                assert r['n_gpu_layers']==0 and len(r['samples_ts'])==3
                assert min(r['samples_ts'])>0
            text=(root/(label+'.err')).read_text()
            peak,elapsed=re.search(r'Sampled peak ([\d.]+) C, elapsed ([\d.]+) s',text).groups()
            writer.writerow([t,cap,reverse,statistics.median(a['samples_ts']),statistics.median(b['samples_ts']),peak,elapsed])
