"""Check the same first five query prefixes across independent paired sessions."""
from pathlib import Path
import sys
import csv
from shutdown import classify
from supervised_report import counters
from vtcm_report import parse


def verify(folder, slots, baseline):
    start, peak, memory, _, psi = counters(folder)
    text = (folder/'out').read_text()
    if classify((folder/'journal').read_text(), 100000) != 'no_error_seen' or 'CDSP session rc=0x0' not in text:
        raise ValueError('session failure')
    rows = parse(text, 44, slots)
    ticks = [tuple(map(int, line.split()[1:])) for line in text.splitlines() if line.startswith('ticks ')]
    if len(ticks) != 12:
        raise ValueError('missing timers')
    for row, tick in zip(rows, ticks):
        i, pc, pf, count = tick
        if row[:3] != tick[:3] or not 0 < count < 2**32:
            raise ValueError('invalid timer')
        name = f'run{i}-pc{pc}-{pf}.bin'
        data = (folder/name).read_bytes()
        if len(data) != 6144 or data != (baseline/name).read_bytes():
            raise ValueError('output changed')
        if i and (data == (folder/f'run0-pc{pc}-{pf}.bin').read_bytes()) != (i == 2):
            raise ValueError('stale or unstable output')
        yield folder.name, slots, i, pc, pf, count, count/19200, start, peak, memory, psi


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('session slots input pc prefill ticks ms start_c peak_c peak_bytes psi'.split())
    writer.writerows(verify(Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])))
