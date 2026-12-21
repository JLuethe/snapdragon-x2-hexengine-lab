"""Retain all three-phase timings from the separate repeated prompt/decode runs."""
from pathlib import Path
import csv,re,json,statistics
root=Path('local/policy')
with Path('results/sustained.csv').open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('cap workload peak_c seconds repeat tokens_per_s'.split())
    for cap in (340,420):
        p=root/f'sustained-{cap}'
        peak,seconds=re.search(r'Sampled peak ([\d.]+) C, elapsed ([\d.]+) s',p.with_suffix('.err').read_text()).groups()
        records=json.loads(p.with_suffix('.json').read_text())
        assert len(records)==2
        for mode,r in zip(('pp128','tg32'),records):
            assert r['repack'] and r['n_threads']==4 and r['n_gpu_layers']==0 and r['build_commit']=='59b7165'
            assert (r['n_prompt'],r['n_gen'])==((128,0) if mode=='pp128' else (0,32))
            samples=r['samples_ts']
            assert len(samples)==48 and all(v>0 for v in samples)
            for i,v in enumerate(samples):w.writerow([cap,mode,peak,seconds,i,v])
            print(cap,mode,peak,seconds,[round(statistics.median(samples[i:i+16]),2) for i in range(0,48,16)])
