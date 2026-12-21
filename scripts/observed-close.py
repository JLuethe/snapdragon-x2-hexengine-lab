"""Verify one private Qwen2.5 A/B/A close and export only relative journal times."""
import csv
import json
from pathlib import Path
import sys
from shutdown import classify, ORDER


def check(folder, reference):
    pid = (folder/'pid').read_text().strip()
    events = [json.loads(line) for line in (folder/'events.jsonl').read_text().splitlines()]
    if not pid.isdigit() or {e['_PID'] for e in events} != {pid} or len({e['_BOOT_ID'] for e in events}) != 1:
        raise ValueError('expected a single process and boot')
    lines = [e['MESSAGE'] for e in events]
    text = '\n'.join(f'hex2_main[{pid}]: {line}' for line in lines)
    result = classify(text, 100000)
    if result != 'listener_107_deinit':
        raise ValueError(f'not the observed shutdown case: {result}')
    times = []
    for marker in [ORDER[0], 'listener_acquire', '::error: 107:', *ORDER[1:]]:
        hits = [int(e['__MONOTONIC_TIMESTAMP']) for e in events if marker in e['MESSAGE']]
        if len(hits) != 1:
            raise ValueError('ambiguous event')
        times.append(hits[0])
    if times != sorted(times):
        raise ValueError('unordered journal')
    expected = [f'run{i}-pc{pc}-{pf}.bin' for i in range(3) for pc in range(2) for pf in range(2)]
    for d in [folder, reference]:
        log = (d/'out').read_text()
        if ((d/'exit').read_text().strip() != '0' or log.count('CDSP session rc=0x0') != 1
                or log.count('trace pc=') != 12 or sorted(p.name for p in d.glob('run*.bin')) != expected):
            raise ValueError('incomplete capture')
    same = 0
    for name in expected:
        a,b = [(d/name).read_bytes() for d in (folder,reference)]
        if len(a) != 6144 or len(b) != 6144:
            raise ValueError('wrong vector size')
        same += a == b
    print(f'{same}/12 identical vectors. Shutdown failed: {result}', file=sys.stderr)
    return [(name, t-times[0]) for name,t in zip(
        ['module_close','deinit_observed','error_107','listener_exit','device_close','domain_done','library_done'],
        times, strict=True)]


if __name__ == '__main__':
    rows = check(*map(Path,sys.argv[1:]))
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['event','journal_offset_us'])
    writer.writerows(rows)
