"""Compare per-mapping page advice on one short-lived anonymous buffer at a time."""
import csv
import mmap
from pathlib import Path
import resource
import sys
import time


def counters():
    vm = dict(row.split() for row in Path('/proc/vmstat').read_text().splitlines())
    huge = next(int(row.split()[1]) for row in Path('/proc/self/smaps_rollup').read_text().splitlines()
                if row.startswith('AnonHugePages:'))
    return [huge, resource.getrusage(resource.RUSAGE_SELF).ru_minflt,
            *(int(vm[k]) for k in ('compact_stall', 'compact_success', 'compact_fail'))]


def probe(huge):
    with mmap.mmap(-1, 128 << 20, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS) as buf:
        buf.madvise(mmap.MADV_HUGEPAGE if huge else mmap.MADV_NOHUGEPAGE)
        before = counters()
        start = time.perf_counter_ns()
        for offset in range(0, len(buf), mmap.PAGESIZE):
            buf[offset] = 1
        ms = (time.perf_counter_ns() - start) / 1e6
        return [int(huge), mmap.PAGESIZE, round(ms, 3),
                *(b-a for a,b in zip(before, counters()))]


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('huge_requested page_bytes touch_ms anon_huge_kib minor_faults host_stalls host_success host_fail'.split())
    for flag in [False, True, True, False] * 2:
        out.writerow(probe(flag))
        sys.stdout.flush()
        time.sleep(.25)
