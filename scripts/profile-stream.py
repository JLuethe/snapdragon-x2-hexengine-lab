"""Profile repeated fixed prompts with checked full greedy outputs."""
from pathlib import Path
import os
import sys
import subprocess
import json
options={
    'mixed':{},
    'prime':dict(HEX2_CPU_CORES=','.join(map(str,range(6,18)))),
    'six':dict(HEX2_CPU_CORES='6,7,8,9,10,11',HEX2_CPU_THREADS='6'),
    'wake':dict(HEX2_PREWAKE_US='100'),
    'small':dict(HEX2_CPU_FRAC='0.15625'),
    'large':dict(HEX2_CPU_FRAC='0.21875'),
}
mode=sys.argv[1]
trial={'smoke':'three','three':'three','probe':'five','five':'five'}.get(mode)
test_ring=trial is not None
smoke=mode in ('smoke','probe')
if test_ring:
    options[mode]={}
names=['math','json','arabic','chinese']
if smoke: names=['math']
if mode=='burst':
    options[mode]=options['small']
    names=names*2
env={k:v for k,v in os.environ.items() if not k.startswith(('HEX2_','GGML_'))}
env.update(LD_LIBRARY_PATH=str(Path('local/listener-stop/src/.libs').resolve()),HEX2_CPU_FRAC='0.2',HEX2_LM_MODE='int8')
env.update(options[mode])
if test_ring:
    folder=Path('local')/(trial+'-slot')
    assert (folder/'verified').is_file()
    if mode=='five': assert Path('local/stream/ring-probe.ok').exists()
    if mode=='three': assert Path('local/stream/ring-smoke.ok').exists()
    env['ADSP_LIBRARY_PATH']=str((folder/'dsp/out').resolve())+';'+env['CDSP_DIR']
steps=2 if smoke else 64
lines=[]
for i,name in enumerate(names):
    ids=list(map(int,Path(f'local/windows/q25/{name}/input.ids').read_text().split()))
    lines.append(json.dumps(dict(cmd='generate',id=i+1,prompt_ids=ids,max_tokens=steps,temp=0,stream=True)))
lines.append(json.dumps(dict(cmd='quit',id=len(names)+1)))
p=subprocess.run(['local/stream/host/hex2_main','local/q25/model.hex2','local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf','--stdio-server','--ctx','4096'],
                 input='\n'.join(lines)+'\n',text=True,stdout=subprocess.PIPE,env=env,check=True)
rows=[r for r in map(json.loads,p.stdout.splitlines()) if r['type']=='done']
assert len(rows)==len(names)
for i,(name,r) in enumerate(zip(names,rows)):
    baseline=json.loads(Path(f'local/free-q25/{name}-cpu.json').read_text())
    assert r['id']==i+1 and r['prompt_tokens']==128 and len(r['tokens'])==steps and r['tokens']==baseline['ids'][:steps]
    r.pop('tokens')
    r['case']=name
print(json.dumps(rows,allow_nan=False))
