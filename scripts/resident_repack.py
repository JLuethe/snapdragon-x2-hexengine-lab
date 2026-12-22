"""Supervised, read-only Qwen3 slice replay. No model initialization or inference."""
import ctypes as c
import json
import hashlib
from pathlib import Path
import sys

from scaled_replay import snapshot, shape_plan
from repack_plan import tensors


def plan(model, scale):
    if scale not in ('4','8','3of8'):
        raise ValueError('scale')
    divisor = 4 if scale=='4' else 8
    factor = 3 if scale=='3of8' else 1
    rows = []
    for (layer, key, k, m, q), full in zip(shape_plan(divisor), tensors(), strict=True):
        name = ('output' if layer < 0 else f'blk.{layer}.{key}') + '.weight'
        dims, kind, offset = model.t[name]
        if tuple(dims) != (k, m*divisor) or kind != {4:12, 6:14}[q] or full != (layer,key,k,m*divisor,q):
            raise ValueError(name)
        m *= factor
        n = k*m//256*(144 if q == 4 else 210)
        start = model.base + offset
        if offset < 0 or start+n*divisor//factor > model.mm.size or start % 32:
            raise ValueError('invalid extent')
        rows.append((layer,k,m,q,start,n))
    if len(rows)!=253 or sum(r[-1] for r in rows)*divisor != 4670533632*factor:
        raise ValueError('byte budget')
    return rows


def sample(phase, layer):
    r = snapshot(layer)
    group = Path('/sys/fs/cgroup') / Path('/proc/self/cgroup').read_text().strip()[4:]
    stats = dict(line.split() for line in (group/'memory.stat').read_text().splitlines())
    r.update(phase=phase, service_thp=int(stats['thp_fault_alloc']),
             io_us=int((group/'io.pressure').read_text().splitlines()[0].split('total=')[1]),
             physical=int(next(line.split()[1] for line in Path('/proc/self/io').read_text().splitlines()
                               if line.startswith('read_bytes:'))))
    print(json.dumps(r), flush=True)
    if r['psi_us']['service'] > 200000:
        raise RuntimeError('diagnostic service stall budget reached')
    if r['current'] >= 1800*2**20:
        raise RuntimeError('approaching service budget')


def resident(libc, addr, n):
    base = addr & ~4095
    size = addr+n-base
    pages = (size+4095)//4096
    vec = (c.c_ubyte*pages)()
    if libc.mincore(c.c_void_p(base), c.c_size_t(size), vec):
        raise OSError('mincore')
    return all(x & 1 for x in vec)


def run(path, scale, mode):
    libc = c.CDLL(None)
    if mode == 'base' and libc.prctl(41,1,0,0,0):
        raise RuntimeError('child THP control')
    if mode not in ('default','base','arena','hybrid') or libc.prctl(42,0,0,0,0) != int(mode=='base'):
        raise RuntimeError('unexpected page policy')
    from replay import GGUFReader, np
    f = Path('local/models/Qwen3-8B-Q4_K_M.gguf')
    before = f.stat()
    model = GGUFReader(f)
    if model.mm.flags.writeable or before.st_size != 5027783488:
        raise ValueError('requires pinned read-only GGUF')
    rows = plan(model, scale)
    lib = c.CDLL(path)
    lib.repack_next.argtypes = [c.c_void_p,c.c_size_t]
    lib.release_arena.restype = None
    for _, k, m, q, _, _ in rows:
        if lib.add_matrix(k,m,q):
            raise RuntimeError('matrix rejected')
    sample('ready',-2)
    if lib.begin_repack():
        raise RuntimeError('arena')
    try:
        if mode=='arena' and lib.arena_base_pages():
            raise RuntimeError('cannot restrict THP advice to the packed arena')
        if mode=='hybrid' and lib.arena_hybrid_pages():
            raise RuntimeError('cannot restrict THP advice to the arena tail')
        sample('arena',-2)
        for layer in range(-1,36):
            group = [r for r in rows if r[0]==layer]
            # Use short private read-only mappings so no source residency accumulates.
            views = []
            for _,_,_,_,start,n in group:
                view = np.memmap(f, mode='r', offset=start, dtype='uint8', shape=(n,))
                if not resident(libc, view.ctypes.data, n):
                    raise RuntimeError('source no longer resident')
                view[::4096].sum(dtype=np.uint64)
                int(view[-1])
                views.append(view)
            sample('source',layer)
            for view in views:
                if lib.repack_next(view.ctypes.data, view.size):
                    raise RuntimeError('repack')
            sample('pack',layer)
            del view, views
        # Hash each tensor in logical order, excluding allocator padding.
        lib.packed_data.argtypes = [c.c_size_t,c.c_size_t]
        lib.packed_data.restype = c.c_void_p
        digest = hashlib.sha256()
        for i, (*_, n) in enumerate(rows):
            addr = lib.packed_data(i,n)
            if not addr:
                raise RuntimeError('invalid packed tensor')
            digest.update((c.c_ubyte*n).from_address(addr))
        print('packed_sha256',digest.hexdigest(),file=sys.stderr)
        sample('verify',35)
        after = f.stat()
        if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):
            raise RuntimeError('input changed')
    finally:
        lib.release_arena()
    sample('release',36)


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],sys.argv[3])
