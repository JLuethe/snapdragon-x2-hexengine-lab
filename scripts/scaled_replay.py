"""Supervised single-process replay. Run once per fresh isolated service."""
import argparse
import ctypes as c
import json
import mmap
from pathlib import Path
import tempfile
import time
from guard import memory_check
from repack_plan import tensors


def snapshot(layer):
    history=[]
    memory_check(history=history)
    sample=history[0]
    vm=dict(s.split() for s in Path('/proc/vmstat').read_text().splitlines())
    buddy=[list(map(int,row.split()[4:])) for row in Path('/proc/buddyinfo').read_text().splitlines()]
    if mmap.PAGESIZE!=4096 or not buddy:
        raise ValueError('requires 4 KiB base pages and buddy data')
    service=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::/')[1]
    stat=dict(line.split() for line in (service/'memory.stat').read_text().splitlines())
    # Local-only inode keys let us compare disjoint siblings across samples.
    siblings={}
    for branch in (service,service.parent):
        for peer in branch.parent.iterdir():
            if peer==branch or not peer.is_dir():
                continue
            try:
                key=str(peer.stat().st_ino)
                line=(peer/'memory.pressure').read_text().splitlines()[0]
                siblings[key]=int(line.split('total=')[1])
            except FileNotFoundError:
                continue
    return dict(siblings=siblings, major_faults=int(stat['pgmajfault']),
                refault_file=int(stat['workingset_refault_file']),
                direct_scan=int(stat['pgscan_direct']),current=int((service/'memory.current').read_text()),file_bytes=int(stat['file']),
                anon_bytes=int(stat['anon']),layer=layer, time_ns=sample['monotonic_ns'],
                psi_us={k:int(v.splitlines()[0].split('total=')[1]) for k,v in sample['psi'].items()},
                huge_capacity=sum(n<<(i-9) for row in buddy for i,n in enumerate(row) if i>=9),
                free_pages=sum(n<<i for row in buddy for i,n in enumerate(row)),
                **{k:int(vm[k]) for k in ('compact_stall','compact_fail','thp_fault_alloc','thp_fault_fallback')},
                **{row.split(':')[0]:int(row.split()[1]) for row in Path('/proc/self/status').read_text().splitlines()
                   if row.startswith(('VmRSS:', 'RssAnon:', 'RssFile:'))})


def shape_plan(divisor):
    if divisor not in (4,8,32):
        raise ValueError('unsupported scale')
    for layer,name,k,m,q in tensors():
        # At 1/32 the output row count is not divisible by eight.
        k,m=(k//2,m//16) if layer<0 and divisor==32 else (k,m//divisor)
        if k%256 or m%8:
            raise ValueError('unsupported matrix')
        yield layer,name,k,m,q


def run(lib, source, retain, divisor, split=False):
    lib.repack_next.argtypes=[c.c_void_p,c.c_size_t]
    lib.release_arena.restype=None
    rows=[]
    for layer,name,k,m,q in shape_plan(divisor):
        if lib.add_matrix(k,m,q):
            raise ValueError('matrix rejected')
        rows.append((layer,name,k*m//256*(144 if q==4 else 210)))
    if sum(r[2] for r in rows)!=4670533632//divisor:
        raise ValueError('unexpected footprint')
    print(json.dumps(snapshot(-2)),flush=True)
    if lib.begin_repack():
        raise RuntimeError('repack arena unavailable')
    if source in ('mapped','disk','clean'):
        lib.source_step.argtypes=[c.c_size_t,c.c_int]
        if lib.source_begin(int(source!='mapped')):
            raise RuntimeError('read-only source unavailable')
    if split:
        print(json.dumps(snapshot(-3)),flush=True)
    held=[]
    try:
        for layer,name,size in rows:
            if source in ('mapped','disk','clean'):
                if lib.source_step(size, 0 if retain else 2 if source=='clean' else 1):
                    raise RuntimeError('mapped repacking failed')
                if layer<0 or name=='ffn_up':
                    print(json.dumps(snapshot(layer)),flush=True)
                    time.sleep(.05)
                continue
            if source=='file':
                with tempfile.TemporaryFile() as f:
                    f.truncate(size)
                    buf=mmap.mmap(f.fileno(), size)
            else:
                buf=mmap.mmap(-1,size,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS)
            addr=c.addressof(c.c_char.from_buffer(buf))
            c.memset(addr,1,size)
            if lib.repack_next(addr,size):
                raise RuntimeError('tensor dispatch failed')
            if retain:
                held.append(buf)
            else:
                buf.close()
            if layer<0 or name=='ffn_up':
                print(json.dumps(snapshot(layer)),flush=True)
                time.sleep(.05)
    finally:
        for buf in held:
            buf.close()
        lib.release_arena()
    # Validate the source after freeing packed storage to avoid charging both again.
    if source in ("mapped","disk","clean") and lib.source_finish():
        raise RuntimeError("readback failed")
    print(json.dumps(snapshot(36)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('library')
    p.add_argument('source', choices=['anon','file','mapped','disk','clean'])
    p.add_argument('--retain',action='store_true')
    size=p.add_mutually_exclusive_group()
    size.add_argument('--quarter',action='store_true',help='supervised private source eviction only')
    size.add_argument('--eighth',action='store_true',help='separate supervised 2 GiB envelope')
    p.add_argument('--split-setup',action='store_true')
    p.add_argument('--base-pages',action='store_true')
    args=p.parse_args()
    if args.base_pages:
        if not args.split_setup or not args.quarter:
            p.error('base pages require split quarter')
        # PR_SET_THP_DISABLE and PR_GET_THP_DISABLE in this disposable child only.
        libc=c.CDLL(None)
        if libc.prctl(41,1,0,0,0)!=0 or libc.prctl(42,0,0,0,0)!=1:
            raise RuntimeError('cannot verify process THP opt-out')
    if args.quarter and (args.source!='clean' or args.retain):
        p.error('quarter requires clean release')
    if args.eighth and args.source not in ('clean','disk'):
        p.error('larger scale restricted to private disk fixtures')
    run(c.CDLL(args.library),args.source,args.retain,4 if args.quarter else 8 if args.eighth else 32,args.split_setup)
