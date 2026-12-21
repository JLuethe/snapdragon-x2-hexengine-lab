"""Generate a portable offline X2 leaderboard from the two labs' verified records."""
import csv
import json
import math
from pathlib import Path
import re
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'results'
BACKENDS={'cpu':'CPU F16 KV','cpu-q8':'CPU Q8 KV','htp':'Hexagon',
          'hex':'HexEngine sketch','hex-full':'HexEngine INT8'}

def entry(model,digest,protocol,metric,unit,backend,samples,quality,revision,source,peak=None):
    samples=list(map(float,samples))
    if len(samples)!=3 or not all(x>0 and math.isfinite(x) for x in samples):
        raise ValueError('expected three positive observations')
    if not re.fullmatch('[a-f0-9]{64}',digest):
        raise ValueError('invalid model hash')
    return dict(model=model,sha256=digest,protocol=protocol,metric=metric,unit=unit,
                backend=backend,median=round(statistics.median(samples),3),low=round(min(samples),3),
                high=round(max(samples),3),quality=quality,revision=revision,peak_c=peak,
                source=source,samples=' '.join(map(str,samples)))

def collect(league):
    with (DATA/'timing.csv').open() as f:
        hashes={r['model']:r['sha256'] for r in csv.DictReader(f)}
    llama='Llama 3.2 1B Q4_0'
    seen=set()
    with league.open() as f:
        for r in csv.DictReader(f):
            if r['sha256']!=hashes[llama] or [r[k] for k in ('n_threads','n_batch','n_ubatch','flash_attn','n_depth')]!=['12','2048','2048','1','0']:
                raise ValueError('incompatible league input')
            key=r['backend'],r['metric']
            if key in seen: raise ValueError('duplicate result')
            seen.add(key)
            yield entry(llama,r['sha256'],'llama-bench · warm · 12 threads',r['metric'],'tok/s',
                        r['backend'],[r['run'+str(i)] for i in (1,2,3)],'unscored',r['revision'],'OpenCL results/x2/league.csv')
    if seen!={(b,m) for b in ('Oryon CPU','OpenCL · tile128','Vulkan','Hexagon · CPU attention')
              for m in ('pp2048','pp4096','tg32')}: raise ValueError('missing league results')
    for model,short in [(llama,'llama'),('Qwen2.5 1.5B Q4_K_M','q25')]:
        path=DATA/f'paired-{short}.json'
        data=json.loads(path.read_text())
        baseline=data['samples']['cpu'][0]['response_sha256']
        for k,label in BACKENDS.items():
            items=data['samples'][k]
            if {r['round'] for r in items}!=set('abc') or not all(
                    r['prefix_cpu']==r['prefix_repeat']==65 and r['response_sha256']==baseline for r in items):
                raise ValueError('missing or changed continuation')
            for field,metric,unit in [('tg','decode 64','tok/s'),('first_ms','first token','ms'),
                                      ('ready_ms','startup','ms'),('rss_kib','process RSS','KiB')]:
                yield entry(model,hashes[model],'paired · 512 IDs · '+data['prompt_sha256'][:12],
                            metric,unit,label,[r[field] for r in items],'65 IDs matched',
                            '9ce915e+cleanup' if k.startswith('hex') else 'b12973',path.name,
                            max(r['peak_c'] for r in items))

def render(rows):
    template=(ROOT/'scripts/league.html').read_text()
    return template.replace('MEASUREMENTS',json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c'))

if __name__=='__main__':
    rows=list(collect(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'snapdragon-x2-opencl-lab/results/x2/league.csv'))
    with (DATA/'league.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (DATA/'league.html').write_text(render(rows))
