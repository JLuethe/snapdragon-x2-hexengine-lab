"""Verify one private Qwen2.5 A/B/A close and export only relative journal times."""
import argparse
import csv
import json
from pathlib import Path
import sys
from shutdown import classify, ORDER


def check(folder, reference, marked=False, allow_clean=False, badstate=False):
    pid = (folder/'pid').read_text().strip()
    events = [json.loads(line) for line in (folder/'events.jsonl').read_text().splitlines()]
    if not pid.isdigit() or {e['_PID'] for e in events} != {pid} or len({e['_BOOT_ID'] for e in events}) != 1:
        raise ValueError('expected a single process and boot')
    lines = [e['MESSAGE'] for e in events]
    text = '\n'.join(f'hex2_main[{pid}]: {line}' for line in lines)
    result = classify(text, 100000)
    confirmed = [line for line in lines if 'Listener badstate' in line]
    if confirmed:
        if (not marked or not allow_clean or result != 'no_error_seen' or
                'Listener stopping' in text or len(confirmed) != 1 or
                not confirmed[0].endswith('Listener badstate 0x8000040d during confirmed last close of domain 100000')):
            raise ValueError('unexpected last-close status')
    if badstate:
        if marked or result != 'listener_badstate_during_close' or 'Listener stopping' in text:
            raise ValueError('expected a separate bad-state failure')
        markers, labels = ['Error 0x8000040d:'], ['badstate']
    elif marked and allow_clean and result == 'no_error_seen' and 'Listener stopping' not in text:
        markers, labels = [], ['confirmed_exit' if confirmed else 'clean_unmarked']
    elif marked:
        stops = [line for line in lines if 'Listener stopping during deinit' in line]
        if (result != 'no_error_seen' or len(stops) != 1 or
                not stops[0].endswith('Listener stopping during deinit of domain 100000')):
            raise ValueError(f'unverified candidate stop: {result}')
        markers = ['Listener stopping during deinit']
        labels = ['deinit_stop']
    elif result == 'listener_107_deinit':
        markers = ['listener_acquire', '::error: 107:']
        labels = ['deinit_observed','error_107']
    else:
        raise ValueError(f'not the observed shutdown case: {result}')
    times = []
    for marker in [ORDER[0], *markers, *ORDER[1:]]:
        hits = [int(e['__MONOTONIC_TIMESTAMP']) for e in events if marker in e['MESSAGE']]
        if len(hits) != 1:
            raise ValueError('ambiguous event')
        times.append(hits[0])
    if times != sorted(times) or times[0] >= times[1] or (markers and times[1] >= times[1+len(markers)]):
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
    if same != 12:
        raise ValueError(f'only {same}/12 vectors match')
    print(f'{same}/12 identical vectors. {labels}: {result}', file=sys.stderr)
    rows = [(name, t-times[0]) for name,t in zip(
        ['module_close',*(labels if markers else []),'listener_exit','device_close','domain_done','library_done'],
        times, strict=True)]
    if confirmed:
        t = int(events[lines.index(confirmed[0])]['__MONOTONIC_TIMESTAMP'])
        if not times[0] < t < times[-3]:
            raise ValueError('last close outside shutdown interval')
        rows.append(('confirmed_exit', t-times[0]))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--marked', action='store_true')
    parser.add_argument('folder', type=Path)
    parser.add_argument('reference', type=Path)
    rows = check(**vars(parser.parse_args()))
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(['event','journal_offset_us'])
    writer.writerows(rows)
