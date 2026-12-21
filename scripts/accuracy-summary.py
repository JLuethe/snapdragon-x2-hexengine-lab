"""Join identical prompt IDs, completion scores and capture logs."""
import json
from pathlib import Path
from statistics import median

def read(folder):
    result=[]
    for i in range(10):
        d=Path('local')/folder/str(i)
        assert (d/'verified').exists()
        result+=json.loads((d/'scored.json').read_text())
    assert len({r['question'] for r in result})==len(result)==100
    return result

device=read('answers')
cpu=read('answers-cpu')
for i,(r,c) in enumerate(zip(device,cpu)):
    assert all(r[k]==c[k] for k in ('index','kind','question','expected')) and r['index']==i
    r.update(cpu_response=c['response'],cpu_correct=c['correct'])
def emit(name,rows):
    Path('results/'+name+'.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
emit('answers',device)
for k in ('correct','cpu_correct'):
    print(k,sum(r[k] for r in device))
print('same text',sum(r['cpu_response']==r['response'] for r in device))
print('different grades',[r['index'] for r in device if r['cpu_correct']!=r['correct']])
rows=[json.loads(p.read_text()) for p in sorted(Path('local/branchpoint').glob('*/summary.json')) if (p.parent/'verified').exists()]
assert len(rows)==10
for x in rows:
    assert len(x['device']['top100'])==100
for mode in ('device','f16'):
    print(mode,[median(x[mode][k] for x in rows if x[mode]) for k in ('top100_overlap','tv','kl')])
emit('branchpoint',rows)
