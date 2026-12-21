"""One free-running greedy continuation per process, with no forced history after prefill."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from time import monotonic

p=argparse.ArgumentParser()
p.add_argument('case')
p.add_argument('mode',choices=['cpu','hmx','first','two'])
p.add_argument('--candidate',action='store_true')
p.add_argument('--share',type=float,choices=[0.15625,0.2,0.21875],default=0.2)
a=p.parse_args()
ids=Path('local/windows/q25')/a.case/'input.ids'
tokens=list(map(int,ids.read_text().split()))
assert len(tokens)==128
base=Path('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
env={k:v for k,v in os.environ.items() if not k.startswith(('HEX2_','GGML_'))}
cpu=a.mode=='cpu'
if cpu:
    env.update(LD_LIBRARY_PATH=env['LAB_LIB']+':'+env['RPC'],ADSP_LIBRARY_PATH=env['LAB_LIB'])
    command=['uclampset','-m','0','-M','480','taskset','-c','0-11','local/greedy',base,ids,'cpu','63','q8']
    body=b'gq'
else:
    rpc=Path('local/listener-stop/src/.libs' if a.candidate else 'local/timed-rpc/src/.libs').resolve()
    assert (rpc/'libcdsprpc.so.1').exists()
    env.update(LD_LIBRARY_PATH=str(rpc),HEX2_CPU_FRAC=str(a.share),HEX2_LM_MODE='int8')
    if a.mode=='first':
        env['HEX2_LAB_FIRST_GEMV']='1'
    if a.mode=='two':
        env['HEX2_LAB_TWO_GEMV']='1'
    host='first' if a.mode=='first' else 'two'
    command=[f'local/{host}/host/hex2_main','local/q25/model.hex2',base,'--stdio-server','--ctx','4096']
    body=(json.dumps(dict(cmd='generate',id=1,prompt_ids=tokens,max_tokens=64,temp=0,stream=True))+
          '\n{"cmd":"quit","id":2}\n').encode()
if env.get("X2_RESCORE"):
    assert a.mode=="hmx" and not env.get("X2_CAPTURE")
    command[0]="local/selective/host/hex2_main"
if env.get("X2_CAPTURE"):
    command[command.index("local/greedy") if cpu else 0]="local/branchpoint/"+("greedy" if cpu else "host/hex2_main")
    if cpu and env.get("X2_F16"):
        command[-1]="f16"
start=monotonic()
lines=subprocess.run(command,input=body,stdout=subprocess.PIPE,env=env,check=True).stdout.splitlines()
if cpu:
    assert lines[0]==b'ready' and lines[-1]==b'done'
    answer=list(map(int,lines[1:-1]))
    prefill=None
else:
    messages=list(map(json.loads,lines))
    assert messages[0]['type']=='ready'
    done,=[m for m in messages if m['type']=='done']
    answer=[m['token_id'] for m in messages if m['type']=='token']
    assert done['tokens']==answer and done['prompt_tokens']==128
    prefill=done['prefill_ms']
assert 0<len(answer)<=64
print(json.dumps(dict(case=a.case,mode=a.mode,ids=answer,prefill_ms=prefill,rate=None if cpu else done['tok_s'],elapsed=monotonic()-start)))
