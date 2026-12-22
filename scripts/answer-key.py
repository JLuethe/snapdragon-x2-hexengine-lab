"""Deterministic short-answer cases. Run each batch inside guard.py."""
import json
import os
from pathlib import Path
import subprocess
import sys
import re
sys.path.insert(0,str(Path('local/upstream/tools').resolve()))
from gguf_to_tokenizer import EdgeTokenizer

def cases():
    colors='red blue green orange purple yellow black pink white grey'.split()
    for i,c in enumerate(colors):
        a,b=12+3*i,7+i
        yield 'add',f'What is {a} + {b}?',a+b
        yield 'subtract',f'What is {a} minus {b}?',a-b
        yield 'multiply',f'What is {b} times {2+i%4}?',b*(2+i%4)
        yield 'min',f'Give the smallest number in [{a}, {b}, {a+b}].',b
        yield 'parity',f'Is {a} even or odd?',('odd' if a%2 else 'even')
        yield 'lookup',f'The cup is {c}. The tray is {colors[i-1]}. What color is the cup?',c
        yield 'json',f'Return the value of k in {{"k":{a},"n":{b}}}.',a
        yield 'span',f'Write the last word of this sentence: Owls sleep near the {c} {colors[i-1]}',colors[i-1]
        yield 'logic',f'Are there more than {b} apples in a box containing exactly {a if i%2 else b} apples? Answer yes or no.',('yes' if i%2 else 'no')
        yield 'units',f'How many minutes are in {i+1} hours?',60*(i+1)

def normalize(text):
    return re.sub(r'[.!]$','',text.strip().casefold()).strip()

def main():
    model=Path('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    tok=EdgeTokenizer(model.resolve(),cache=Path('local/q25/tokenizer'))
    group=int(sys.argv[1])
    assert 0<=group<10
    batch=list(cases())[group*10:group*10+10]
    suite=os.environ.get("X2_KEY_SUITE","original")
    if suite not in ("original","domain"): raise ValueError(suite)
    if suite=="domain":
        from domain_cases import cases as domain
        batch=list(domain())[group*10:group*10+10]
    cpu=len(sys.argv)==3 and sys.argv[2]=='cpu'
    d=Path('local/answers-cpu' if cpu else ('local/answers-repeat' if os.getenv('X2_REPEAT')=='1' else 'local/answers'))/str(group)
    if suite=="domain": d=d.parent.with_name(d.parent.name+"-domain")/str(group)
    if 'X2_RESULTS' in os.environ:
        d=Path(os.environ['X2_RESULTS'])/d.parent.name/str(group)
    d.mkdir(parents=True)
    data=[]
    for i,(kind,question,answer) in enumerate(batch):
        text=tok.apply_chat_template([dict(role='user',content=question+' Reply with only the answer, one word or a number in digits. No units.')])
        ids=tok.encode(text)
        assert 1<len(ids)<128
        data.append(dict(index=10*group+i,kind=kind,question=question,expected=str(answer),ids=ids))
    req=[dict(cmd='generate',id=i+1,prompt_ids=r['ids'],max_tokens=10,temp=0,stream=True) for i,r in enumerate(data)]
    req.append(dict(cmd='quit',id=11))
    env={k:v for k,v in os.environ.items() if not k.startswith(('HEX2_','GGML_'))}
    env.update(LD_LIBRARY_PATH=str(Path('local/listener-stop/src/.libs').resolve()),HEX2_CPU_FRAC='0.2',HEX2_LM_MODE='int8')
    if cpu:
        env.update(LD_LIBRARY_PATH=env['LAB_LIB']+':'+env['RPC'],ADSP_LIBRARY_PATH=env['LAB_LIB'])
        seed=d/'seed.ids'
        seed.write_text(' '.join(map(str,data[0]['ids'])))
        body=''.join('b'+str(len(r['ids']))+' '+' '.join(map(str,r['ids'])) for r in data)+'q'
        raw=subprocess.run(['uclampset','-m','0','-M','380','taskset','-c','0-11','local/cpu-key',model,seed,'cpu','9','q8'],
          text=True,input=body,stdout=subprocess.PIPE,check=True,env=env).stdout
        (d/'raw.txt').write_text(raw)
        assert raw.startswith('ready\n') and raw.endswith('done\n')
        done=[dict(id=i+1,prompt_tokens=len(data[i]['ids']),tokens=list(map(int,row.split())))
              for i,row in enumerate(raw[6:].split('done\n')[:-1])]
    else:
        if 'X2_SHELL_DIR' in env:
            shell=Path(env['X2_SHELL_DIR'])/'fastrpc_shell_unsigned_3'
            (d/shell.name).symlink_to(shell.resolve(strict=True))
        with subprocess.Popen([Path('local/two/host/hex2_main').resolve(),Path('local/q25/model.hex2').resolve(),model.resolve(),'--stdio-server','--ctx','4096'],
                stdin=subprocess.PIPE,text=True,stdout=subprocess.PIPE,env=env,
                cwd=d if 'X2_SHELL_DIR' in env else None) as proc:
            (d/'pid').write_text(str(proc.pid))
            raw,_=proc.communicate(''.join(json.dumps(r)+'\n' for r in req))
            (d/'raw.jsonl').write_text(raw)
            if proc.returncode:
                raise RuntimeError('server failed')
        done=[r for r in map(json.loads,raw.splitlines()) if r['type']=='done']
    assert len(done)==10
    for i,(r,msg) in enumerate(zip(data,done)):
        assert msg['id']==i+1 and msg['prompt_tokens']==len(r.pop('ids'))
        value=tok.decode(msg['tokens'])
        r.update(response=value,correct=normalize(value)==r['expected'])
    (d/'scored.json').write_text(json.dumps(data,indent=2))
    print(group,sum(r['correct'] for r in data))
if __name__=='__main__': main()
