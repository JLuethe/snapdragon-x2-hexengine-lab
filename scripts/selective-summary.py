"""Evaluate rescoring at close decisions on the free-generation suite."""
import json
from pathlib import Path
import re
rows=[]
for name in 'harbor puzzle editor lesson budget letter types weather unit museum'.split():
    d=Path('local/selective')/name
    assert d.with_suffix('.ok').is_file()
    read=lambda p:json.loads(p.read_text())['ids']
    cpu=read(Path(f'local/ranked/{name}-cpu.json'))
    standard=read(Path(f'local/ranked/{name}-0.2.json'))
    ids=read(d.with_suffix('.json'))
    log=d.with_suffix('.log').read_text()
    scores=[(int(a),int(b)) for a,b in re.findall(r'^rescore (\d+) (\d+)$',log,re.M)]
    assert len(ids)<=len(scores)<=len(ids)+1 and all(n>0 for n,_ in scores)
    prefix=next((i for i,(x,y) in enumerate(zip(cpu,ids)) if x!=y),min(len(cpu),len(ids)))
    rows.append(dict(case=name,length=len(ids),cpu_match=cpu==ids,prefix=prefix,same=standard==ids,
                     scores=len(scores),contested=sum(n>1 for n,_ in scores),flips=sum(f for _,f in scores),
                     peak=float(re.search(r'Sampled peak ([\d.]+)',log)[1])))
print(json.dumps(rows,indent=2))
