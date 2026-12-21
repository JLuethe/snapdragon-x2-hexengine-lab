"""Inspect a local GGUF or start one bounded loopback server in the guard."""
import argparse
import json
import os
import sys
import time
from pathlib import Path
from collections import Counter
import guard

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root.parent/'gguf-precision-lab'))
from gguf_lab.headers import local_gguf

def cores():
    ids=sorted(os.sched_getaffinity(0))
    def capacity(i):
        p=Path(f'/sys/devices/system/cpu/cpu{i}/cpu_capacity')
        return int(p.read_text()) if p.exists() else 1
    return sorted(ids,key=lambda i:-capacity(i))

def advise(architecture,peak,pool):
    if peak>=58: return [],'cool before starting'
    # Conservative profile pending broader numerical and sustained thermal validation.
    n=2 if peak>=48 or architecture in ('nemotron_h_moe','qwen35moe','qwen4moe') else 4
    return pool[:n],'CPU prefill and generation'

def inspect(model):
    rows,size,meta=local_gguf(model)
    arch=meta['general.architecture']
    peak,free=guard.check(guard.sensors(),model.parent)
    selected,reason=advise(arch,peak,cores())
    mem=int(next(r.split()[1] for r in Path('/proc/meminfo').read_text().splitlines() if r.startswith('MemAvailable:')))*1024
    return dict(architecture=arch,weights_bytes=size,tensors=len(rows),available_bytes=mem,
                experts=meta.get(arch+'.expert_count',0),peak_c=peak,free_bytes=free,
                cpu_capacity_order=cores(),cpus=selected,policy=reason,
                render_nodes=len(list(Path('/dev/dri').glob('renderD*'))),
                rpc_nodes=len(list(Path('/dev').glob('*fastrpc*'))),
                precision='default CPU',formats=dict(Counter(str(t.dtype) for t in rows)))

def select_binary(primary,backup):
    for path in (primary,backup):
        if path and path.is_file() and os.access(path,os.X_OK):
            return path.resolve()
    raise FileNotFoundError('no executable local CPU server')

def dashboard(info,peak,free,available):
    state='wait' if peak>=58 or available<info['weights_bytes']+2*guard.GIB else 'ready for preflight'
    return '\n'.join([
        f"Snapdragon X2   |   {info['architecture']}   |   {state}",
        f"Peak {peak:4.1f} C   RAM available {available/guard.GIB:5.1f} GiB   Storage free {free/guard.GIB:5.1f} GiB",
        f"Model {info['weights_bytes']/guard.GIB:.2f} GiB   Tensors {info['tensors']}   Experts {info['experts']}",
        f"CPU cores {info['cpus']}   Render nodes {info['render_nodes']}   RPC nodes {info['rpc_nodes']}",
        f"Prompt {info['prefill']}   Generation {info['decode']}   |   {info['policy']}",
        "History   results/history-x2.html"
    ])

def main():
    p=argparse.ArgumentParser()
    p.add_argument('model',type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--serve',action='store_true')
    mode.add_argument('--dashboard',action='store_true')
    p.add_argument('--fallback-server',type=Path)
    mode.add_argument('--watch',action='store_true')
    p.add_argument('--seconds',type=int,default=120)
    p.add_argument('--port',type=int,default=8181)
    p.add_argument('--server',type=Path,default=root.parent/'snapdragon-x2-opencl-lab/.lab/host/bin/llama-server')
    a=p.parse_args()
    if a.model.suffix.lower()!='.gguf':p.error('supply a local GGUF')
    r=inspect(a.model)
    r.update(prefill='CPU',decode='CPU')
    if not a.dashboard:print(json.dumps(r),flush=True)
    if a.watch or a.dashboard:
        if not 1<=a.seconds<=900:p.error('invalid watch duration')
        until=time.monotonic()+a.seconds
        paths=guard.sensors()
        while time.monotonic()<until:
            peak,free=guard.check(paths,a.model.parent)
            available=next(row.split()[1] for row in Path('/proc/meminfo').read_text().splitlines() if row.startswith('MemAvailable:'))
            if a.dashboard:
                print(('\033[H\033[2J' if sys.stdout.isatty() else '')+dashboard(r,peak,free,int(available)*1024),flush=True)
                if not sys.stdout.isatty():return
            else:
                print(json.dumps(dict(peak_c=peak,free_bytes=free,available_kib=int(available))),flush=True)
            time.sleep(.2)
    if not a.serve:return
    if not r['cpus'] or not 1<=a.seconds<=900 or not 1024<=a.port<=65535:p.error('check temperature, duration and port')
    if r['weights_bytes']+2*guard.GIB>r['available_bytes']:p.error('insufficient model headroom')
    try:binary=select_binary(a.server,a.fallback_server)
    except FileNotFoundError as error:p.error(str(error))
    if binary!=a.server.resolve():print('Primary CPU executable unavailable. Using configured fallback.',file=sys.stderr)
    n=str(len(r['cpus']))
    command=[sys.executable,str(root/'scripts/guard.py'),'--stop-c','65','--seconds',str(a.seconds),
        '--growth-gib','0','--','taskset','-c',','.join(map(str,r['cpus'])),'uclampset','-m','0','-M','340',
        str(binary),'--offline','-m',str(a.model.resolve()),'--device','none','-ngl','0','-t',n,'-tb',n,
        '-c','1024','--parallel','1','--host','127.0.0.1','--port',str(a.port),'--alias','x2']
    env=os.environ.copy()
    for key in list(env):
        if key.startswith(('LLAMA_ARG_', 'GGML_')) or key in ('LD_PRELOAD','LD_LIBRARY_PATH'):env.pop(key,None)
    os.execve(sys.executable,command,env)
if __name__=='__main__':main()
