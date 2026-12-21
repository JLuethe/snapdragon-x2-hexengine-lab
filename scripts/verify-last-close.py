"""Offline verification of the ten independent last-close runs and two-handle probe."""
import csv
from pathlib import Path
import subprocess
import sys
import re

root = Path(sys.argv[1])
reference = root/'observed'
expected = (root/'last.sha256').read_bytes()
if len(expected.splitlines()) != 3:
    raise ValueError('missing artifact identities')
with Path('results/last-close.csv').open() as f:
    rows = list(csv.reader(f))[1:]
if len(rows) != 10:
    raise ValueError('expected ten rows')
pids = set()
for i, row in enumerate(rows, 1):
    case = root/f'last-run-{i}'
    if (root/f'last-run-{i}.sha256').read_bytes() != expected:
        raise ValueError('changed build')
    pids.add((case/'pid').read_text().strip())
    actual = subprocess.check_output([sys.executable,'scripts/repeat-close.py',case,reference],text=True)
    if [str(i), *next(csv.reader([actual]))] != row:
        raise ValueError(f'case {i} disagrees with published values')
if len(pids) != 10:
    raise ValueError('expected independent processes')
handles = root/'last-handles'
if (handles/'exit').read_text().strip() != '0' or (handles/'out').read_text().splitlines() != [
        'opened=2 rc=0','closed slot=1 rc=0','closed slot=0 rc=0']:
    raise ValueError('two-handle test failed')
journal = (handles/'journal').read_text()
if re.search(r'\berror\b|failed|device lost|subsystem restart',journal,re.I):
    raise ValueError('two-handle journal contains errors')
if re.findall(r'num of open handles: (\d+)',journal) != ['1','0']:
    raise ValueError('unexpected handle counts')
markers = ['num of open handles: 0','Listener badstate 0x8000040d during confirmed last close of domain 100000',
           'listener thread exiting','close_device_node: closed dev','domain_deinit done','fastrpc_apps_user_deinit done']
if any(journal.count(m)!=1 for m in markers) or [journal.index(m) for m in markers] != sorted(journal.index(m) for m in markers):
    raise ValueError('unexpected two-handle shutdown')
print('Ten unique processes verified, two-handle lifecycle verified')
