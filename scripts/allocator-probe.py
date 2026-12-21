"""Touch a bounded ggml CPU allocation with default and process-local THP policies."""
import ctypes as c
import json
from pathlib import Path
import resource
import sys
import time


def huge_kib():
    return next(int(s.split()[1]) for s in Path('/proc/self/smaps_rollup').read_text().splitlines()
                if s.startswith('AnonHugePages:'))


if sys.argv[2] == 'disable':
    libc = c.CDLL(None, use_errno=True)
    # Linux PR_SET_THP_DISABLE for this short-lived process only.
    if libc.prctl(41, 1, 0, 0, 0) != 0:
        raise OSError(c.get_errno(), 'prctl')
elif sys.argv[2] != 'default':
    raise ValueError('invalid policy')

lib = c.CDLL(sys.argv[1])
lib.ggml_aligned_malloc.argtypes = [c.c_size_t]
lib.ggml_aligned_malloc.restype = c.c_void_p
lib.ggml_aligned_free.argtypes = [c.c_void_p, c.c_size_t]
lib.ggml_aligned_free.restype = None
size = 128 << 20
before = huge_kib()
faults = resource.getrusage(resource.RUSAGE_SELF).ru_minflt
start = time.perf_counter_ns()
ptr = lib.ggml_aligned_malloc(size)
if not ptr:
    raise MemoryError()
try:
    c.memset(ptr, 1, size)
    elapsed = time.perf_counter_ns() - start
    print(json.dumps(dict(policy=sys.argv[2], bytes=size, elapsed_ms=elapsed/1e6,
                          huge_kib=huge_kib()-before,
                          minor_faults=resource.getrusage(resource.RUSAGE_SELF).ru_minflt-faults)))
finally:
    lib.ggml_aligned_free(ptr, size)
