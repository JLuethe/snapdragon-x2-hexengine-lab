"""Verify one supervised shutdown. A clean non-trigger is counted separately."""
import argparse
from pathlib import Path
import re
from runpy import run_path
import sys

check = run_path(str(Path(__file__).with_name('observed-close.py')))['check']

parser = argparse.ArgumentParser()
parser.add_argument('--audit-badstate', action='store_true', help='report a failed case and return nonzero')
parser.add_argument('folder', type=Path)
parser.add_argument('reference', type=Path)
args = parser.parse_args()
folder, reference = args.folder, args.reference
events = dict(check(folder, reference, marked=not args.audit_badstate, allow_clean=True, badstate=args.audit_badstate))
log = (folder/'log').read_text()
journal = (folder/'journal').read_text()
if args.audit_badstate:
    journal = '\n'.join(line for line in journal.splitlines() if 'Error 0x8000040d: listener response with result 0x0 ' not in line)
if re.search(r'\b(error|failed|fatal|panic|timeout expired)\b|device lost|subsystem restart', journal+'\n'+log, re.I):
    raise ValueError('inspect device logs')
if any(int(line.split()[1]) for line in (folder/'memory-events').read_text().splitlines()):
    raise ValueError('unexpected memory pressure')
start, = re.findall(r'Preflight \d+ sensors, ([\d.]+) C',log)
peak, = re.findall(r'Sampled peak ([\d.]+) C',log)
if not 0<float(start)<58 or not float(start)<=float(peak)<75:
    raise ValueError('invalid temperatures')
status = 'badstate' if args.audit_badstate else 'confirmed_exit' if 'confirmed_exit' in events else 'clean'
print(status,int('deinit_stop' in events),12,start,peak,int((folder/'memory-peak').read_text()),
      events.get('deinit_stop',''),events.get('badstate', events.get('confirmed_exit','')),events['listener_exit'],events['library_done'],sep=',')
if args.audit_badstate:
    sys.exit(2)
