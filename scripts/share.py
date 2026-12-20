"""Guarded Llama FFN and output head comparisons. Requires a validated model."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

def one(args,name,fraction,head,verify=False):
    folder=args.output
    env=dict(os.environ,LD_LIBRARY_PATH=os.environ['RPC'],HEX2_CPU_FRAC=str(fraction),
             HEX2_LM_MODE=head,HEX2_PROMPT_IDS=str(args.ids))
    if verify:
        env['HEX2_LM_VERIFY']='1'
    log=folder/(name+'.log')
    start=int(time.time())
    with log.open('x') as f:
        subprocess.run([sys.executable,'scripts/guard.py','--seconds','30','--growth-gib','1','--',
          'stdbuf','-oL','local/fixed/host/hex2_main',args.image,args.gguf,'64','--ctx','4096'],
          env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
    text=log.read_text()
    journal=subprocess.check_output(['journalctl','--user','-t','hex2_main','--since','@'+str(start),
                                     '--no-pager'],text=True)
    (folder/(name+'.journal')).write_text(journal)
    if ('CDSP session rc=0x0' not in text or '64 tokens generated' not in text or
            'Prefill (64 toks' not in text or 'Q8_0 KV' not in text or
            re.search('device lost|subsystem restart|fastrpc_munmap failed|fatal error',journal,re.I)):
        raise RuntimeError('inspect '+name)
    def value(pattern):
        return float(re.search(pattern,text)[1])
    if verify and not re.search(r'\b0 / 65 argmax mismatches',text):
        raise ValueError('head verification failed')
    return dict(name=name,fraction=fraction,head=head,verify=verify,
        neurons=int(value(r'CPU owns (\d+)/8192')),tps=value(r'TOTAL M=1 decode .*?-> ([\d.]+)'),
        head_ms=value(r'Decode LM head\s+: ([\d.]+)'),peak=value(r'Sampled peak ([\d.]+)'),
        dsp_wait_ms=value(r'DSP waits for CPU partials ([\d.]+)') if fraction else None,
        cpu_wait_ms=value(r'CPU waits for exports ([\d.]+)') if fraction else None)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('gguf',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    a.ids=Path('local/64.ids')
    a.image=Path('local/one.hex2')
    if (len(a.ids.read_text().split())!=64 or a.gguf.stat().st_size!=773025920 or
        a.image.stat().st_size!=1342169088 or any(k.startswith('HEX2_') for k in os.environ)):
        raise ValueError('use the original clean Llama control')
    a.output.mkdir(exist_ok=False)
    rows=[]
    def step(*params):
        time.sleep(4)
        r=one(a,*params)
        rows.append(r)
        print(json.dumps(r),flush=True)
        with (a.output/'samples.jsonl').open('a') as f:
            f.write(json.dumps(r)+'\n')
    step('verify',.2,'sketch',True)
    settings=[(.2,'sketch'),(0,'sketch'),(.125,'sketch'),(.25,'sketch'),(.2,'int8')]
    for j in range(3):
        for i,(fraction,head) in enumerate(settings):
            step(f'round{j}-{i}',fraction,head)
        settings.reverse()

if __name__=='__main__':
    main()
