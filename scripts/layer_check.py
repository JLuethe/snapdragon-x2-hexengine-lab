"""Check a single bounded live query session, preserving raw telemetry locally."""
import csv
from pathlib import Path
import sys

from natural_projection import check, GGUFReader
from shutdown import classify
from supervised_report import counters


def validate(folder, block):
    start, peak, memory, available, psi = counters(folder)
    if (classify((folder/'journal').read_text(), 100000) != 'no_error_seen'
            or 'CDSP session rc=0x0' not in (folder/'out').read_text()
            or len(list(folder.glob('run*-pc*-*.bin'))) != 12):
        raise ValueError('invalid DSP session')
    model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    rows = list(check(model, folder, 6, block))
    for i in (0, 1):
        hvx, hmx = rows[i], rows[i+3]
        if max(hvx[3], hmx[3]) > .01 or max(hvx[-1], hmx[-1]) > .1:
            raise ValueError('projection mismatch, inspect before continuing')
        yield block, i, *hvx[3:], *hmx[3:], start, peak, memory, available, psi


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('block input hvx q8 hvx_gap hmx staged hmx_gap start_c peak_c peak_bytes available_kib psi'.split())
    out.writerows(validate(Path(sys.argv[1]), int(sys.argv[2])))
