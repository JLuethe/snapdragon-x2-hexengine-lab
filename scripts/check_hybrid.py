"""Guarded 1/32 CPU_REPACK correctness check using synthetic inputs only."""
import ctypes as c
import hashlib
from pathlib import Path
import sys

from scaled_replay import shape_plan


def flags(address):
    with Path('/proc/self/smaps').open() as maps:
        hit = False
        for line in maps:
            first = line.split()[0]
            if '-' in first:
                lo, hi = (int(x, 16) for x in first.split('-'))
                hit = lo <= address < hi
            if hit and first == 'VmFlags:':
                return set(line.split()[1:])
    raise ValueError('missing mapping flags')


def check(lib, mode):
    sizes = []
    for _, _, k, m, bits in shape_plan(32):
        if lib.add_matrix(k, m, bits):
            raise ValueError('invalid synthetic geometry')
        sizes.append(k*m//256 * (144 if bits == 4 else 210))
    if len(sizes) != 253 or sum(sizes) != 145954176 or lib.begin_repack():
        raise ValueError('cannot allocate scaled arena')
    try:
        if mode == 'hybrid' and lib.arena_hybrid_pages():
            raise ValueError('tail advice failed')
        if mode == 'arena' and lib.arena_base_pages():
            raise ValueError('arena advice failed')
        buf = c.create_string_buffer(max(sizes))
        for i, size in enumerate(sizes):
            c.memset(buf, i % 63 + 1, size)
            if lib.repack_next(buf, size):
                raise ValueError('repack failed')
            if i == 0 and not lib.arena_hybrid_pages():
                raise ValueError('late policy change accepted')
        digest = hashlib.sha256()
        markers = []
        for i, size in enumerate(sizes):
            data = lib.packed_data(i, size)
            if not data:
                raise ValueError('missing output')
            digest.update((c.c_ubyte*size).from_address(data))
            markers.append(data+size//2)
        # Compare the actual mapping policy with the destination layout, not
        # the number of huge pages the kernel happened to have available.
        lo = min(lib.packed_data(i,n) for i,n in enumerate(sizes))
        boundary = lo + sum(sizes)*3//4
        for address in (min(markers), max(markers),
                        max(a for a in markers if a < boundary-8192),
                        min(a for a in markers if a > boundary+8192)):
            expected = mode == 'arena' or (mode == 'hybrid' and address > boundary)
            if ('nh' in flags(address)) != expected:
                raise ValueError(f'unexpected page advice for {mode}')
        return digest.digest()
    finally:
        lib.release_arena()


if __name__ == '__main__':
    lib = c.CDLL(sys.argv[1])
    lib.release_arena.restype = None
    lib.repack_next.argtypes = [c.c_void_p,c.c_size_t]
    lib.packed_data.argtypes = [c.c_size_t,c.c_size_t]
    lib.packed_data.restype = c.c_void_p
    if not lib.arena_hybrid_pages():
        raise ValueError('missing arena accepted')
    results = [check(lib, mode) for mode in ('default','hybrid','arena')]
    if len(set(results)) != 1:
        raise ValueError('packed bytes differ')
    print('253 tensors x 3 policies, identical packed bytes and expected mapping flags')
