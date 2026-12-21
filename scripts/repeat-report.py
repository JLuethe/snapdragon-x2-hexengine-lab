"""Compare raw DSP token IDs on two verified runs and the frozen CPU answers."""
import json,re
from pathlib import Path

def batch(folder,index):
    p=Path('local')/folder/str(index)
    assert (p/'verified').is_file()
    done=[r for r in map(json.loads,(p/'raw.jsonl').read_text().splitlines()) if r['type']=='done']
    rows=json.loads((p/'scored.json').read_text())
    assert len(done)==len(rows)==10
    peak=float(re.search(r'Sampled peak ([\d.]+)',p.with_suffix('.log').read_text())[1])
    return rows,done,peak

archive=json.loads(Path('results/answers.json').read_text())
print('batch,correct,repeat_token_exact,archived_cpu_text_exact,peak_c')
for i in range(10):
    a,first,_=batch('answers',i)
    b,second,peak=batch('answers-repeat',i)
    same=cpu=0
    for j,(x,y,r,t) in enumerate(zip(a,b,first,second)):
        assert r['id']==t['id']==j+1 and r['prompt_tokens']==t['prompt_tokens']
        assert x['index']==y['index']==i*10+j
        base=archive[y['index']]
        assert x['question']==y['question']==base['question'] and x['expected']==y['expected']
        same+=r['tokens']==t['tokens']
        cpu+=base['cpu_response']==y['response']
    print(i,sum(r['correct'] for r in b),same,cpu,peak,sep=',')
