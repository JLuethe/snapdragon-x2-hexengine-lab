"""Negative checks on temporary copies of the small supervised capture."""
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

check = run_path(str(Path(__file__).with_name('observed-close.py')))['check']
source, reference = map(Path, sys.argv[1:])
with TemporaryDirectory() as temp:
    dest = Path(temp)
    for name in ['pid','out','exit',*(p.name for p in source.glob('run*.bin'))]:
        (dest/name).write_bytes((source/name).read_bytes())
    events = (source/'events.jsonl').read_text().splitlines()
    index, = [i for i,e in enumerate(events) if 'Listener stopping during deinit' in e]

    def reject(lines):
        (dest/'events.jsonl').write_text('\n'.join(lines))
        try:
            check(dest, reference, True)
        except ValueError:
            return
        raise AssertionError('accepted invalid capture')

    other = json.loads(events[index])
    other['MESSAGE'] = other['MESSAGE'].replace('domain 100000','domain 100001')
    reject(events[:index]+events[index+1:])
    reject(events[:index]+[events[index]]+events[index:])
    reject(events[:index]+[json.dumps(other)]+events[index+1:])
    other['MESSAGE'] = 'listener_android.c:197::error: 107: AEE_SUCCESS == nErr'
    reject(events[:index]+[json.dumps(other)]+events[index:])
    vector = dest/'run1-pc1-1.bin'
    data = bytearray(vector.read_bytes())
    data[0] ^= 1
    vector.write_bytes(data)
    reject(events)
    print('Rejected missing, duplicate and wrong-domain markers, injected error and changed vector')
