"""Compare warm-start-free Qwen2.5 sessions without exposing generated content."""
from pathlib import Path
import json
import hashlib
from statistics import median
import re
from shutdown import classify
from collections import Counter
from diverse import cases

root=Path('local/ranked')
labels=Counter()
def sample(name,mode):
    key=f'{name}-{mode}'
    assert (root/(key+'.ok')).exists()
    return json.loads((root/(key+'.json')).read_text())

def score(name,mode,novel=False):
    row=sample(name,mode)
    if novel:
        cpu=sample(name,'cpu')
    else:
        cpu=json.loads(Path(f'local/free-q25/{name}-cpu.json').read_text())
    log=(root/f'{name}-{mode}.err').read_text()
    label=classify((root/f'{name}-{mode}.journal').read_text())
    labels[label]+=1
    ids=row['ids']
    assert row['case']==cpu['case']==name and cpu['mode']=='cpu'
    assert row['mode']==(mode if mode in ('first','two') else 'hmx')
    def digest(seq):
        return hashlib.sha256(json.dumps(seq,separators=(',',':')).encode()).hexdigest()
    prefix=next((i for i,(x,y) in enumerate(zip(ids,cpu['ids'])) if x!=y),min(len(ids),len(cpu['ids'])))
    result=dict(case=name,sha256=digest(ids),cpu_sha256=digest(cpu["ids"]),cpu_tokens=len(cpu["ids"]),tokens=len(ids),exact=ids==cpu['ids'],prefix=prefix,
                prefill_ms=row['prefill_ms'],rate=row['rate'],journal=label,
                neurons=int(re.search(r'CPU owns (\d+)/8960',log)[1]),
                peak=float(re.search(r'Sampled peak ([\d.]+)',log)[1]))
    if mode=='0.2' and not novel:
        original=json.loads(Path(f'local/free-q25/{name}-hmx.json').read_text())
        result['previous_exact']=ids==original['ids']
    return result

data={}
for mode in ['0.15625','0.2','0.21875']:
    rows=[score(n,mode) for n in [*cases(),'prose','code']]
    data[mode]=dict(rate=median(r['rate'] for r in rows),prefill=median(r['prefill_ms'] for r in rows),
                    exact=sum(r['exact'] for r in rows),samples=rows)
names='harbor puzzle editor lesson budget letter types weather unit museum'.split()
data['novel']={}
for mode in ['0.2','first','two']:
    rows=[score(n,mode,True) for n in names]
    data['novel'][mode]=dict(exact=sum(r['exact'] for r in rows),prefix=sum(r['prefix'] for r in rows),
                            prefill=median(r['prefill_ms'] for r in rows),samples=rows)
data['journals']=labels
print(json.dumps(data,indent=2,allow_nan=False))
