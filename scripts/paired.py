"""Run one model/backend within guard.py. Keep token lists under local/."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
from time import perf_counter

def run(args):
    prefix=Path('local')
    if args.model=='llama':
        gguf=prefix/'models/Llama-3.2-1B-Instruct-Q4_0.gguf'
        image=prefix/'one.hex2'
        ids=prefix/f'{args.length}.ids'
    else:
        gguf=prefix/'models/qwen2.5-1.5b-instruct-q4_k_m.gguf'
        image=prefix/'q25/model.hex2'
        ids=prefix/f'q25/{args.length}.ids'
    tokens=list(map(int,ids.read_text().split()))
    assert len(tokens)==args.length
    lib=os.environ['LAB_LIB']
    rpc=os.environ['RPC']
    env={k:v for k,v in os.environ.items() if not k.startswith(('HEX2_','GGML_'))}
    engine=args.backend.startswith('hex')
    htp=args.backend=='htp'
    if args.performance_cores and (engine or htp):
        raise ValueError('affinity sweep is CPU-only')
    affinity='6-17' if args.performance_cores else '0-11'
    if engine:
        env.update(LD_LIBRARY_PATH=rpc,HEX2_CPU_FRAC='0.20',
                   HEX2_LM_MODE='int8' if args.backend=='hex-full' else 'sketch')
        cmd=['local/fixed/host/hex2_main',image,gguf,'--stdio-server','--ctx','4096']
    else:
        env.update(LD_LIBRARY_PATH=lib+':'+rpc,ADSP_LIBRARY_PATH=lib,
                   GGML_HEXAGON_MM_SELECT='2',GGML_HEXAGON_FA_SELECT='0')
        cmd=['uclampset','-m','0','-M','480','taskset','-c',affinity,'local/greedy',gguf,ids,
             'htp' if htp else 'cpu',str(args.steps),'q8' if args.backend=='cpu-q8' else 'f16']
    result=dict(affinity='native' if engine else affinity,model=args.model,backend=args.backend,prompt=len(tokens),
                ids_sha256=hashlib.sha256(ids.read_bytes()).hexdigest(),runs=[])
    start=perf_counter()
    with subprocess.Popen(cmd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        def read():
            line=proc.stdout.readline()
            if not line:
                raise RuntimeError('unexpected EOF')
            return json.loads(line) if engine else line.strip().decode()
        def send(data):
            proc.stdin.write(data)
            proc.stdin.flush()
        try:
            ready=read()
            assert (ready['type'] if engine else ready)=='ready',ready
            result['ready_ms']=(perf_counter()-start)*1e3
            for i in range(2):
                body=json.dumps(dict(cmd='generate',id=i+1,prompt_ids=tokens,max_tokens=args.steps+1,
                                     temp=0,stream=True)).encode()+b'\n' if engine else b'g'
                seq=[]
                times=[]
                begin=perf_counter()
                send(body)
                while True:
                    msg=read()
                    if engine:
                        if msg['type']=='done':
                            assert seq==msg['tokens']
                            break
                        assert msg['type']=='token',msg
                        token=msg['token_id']
                    else:
                        if msg=='done':
                            break
                        token=int(msg)
                    times.append(perf_counter()-begin)
                    seq.append(token)
                if len(seq)!=args.steps+1:
                    raise RuntimeError(f'early EOS after {len(seq)} tokens')
                result['runs'].append(dict(tokens=seq,first_ms=times[0]*1000,
                    decode_ms=(times[-1]-times[0])*1000,tg=args.steps/(times[-1]-times[0])))
            send(b'{"cmd":"quit","id":3}\n' if engine else b'q')
            if proc.wait(timeout=10)!=0:
                raise RuntimeError('worker failed')
        finally:
            if proc.poll() is None:
                proc.kill()
    result['rss_kib']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    result['repeat_exact']=result['runs'][0]['tokens']==result['runs'][1]['tokens']
    print(json.dumps(result,allow_nan=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',choices=['llama','q25'])
    p.add_argument('backend',choices=['cpu','cpu-q8','htp','hex','hex-full'])
    p.add_argument('length',type=int,choices=[64,512])
    p.add_argument('steps',type=int,choices=[4,64])
    p.add_argument('--performance-cores',action='store_true')
    run(p.parse_args())
