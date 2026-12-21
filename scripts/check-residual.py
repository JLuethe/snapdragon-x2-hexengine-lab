"""Construct synthetic counters around archived unpatched rows. CPU only."""
from pathlib import Path
import csv
from io import StringIO
import subprocess
import sys
import tempfile
from residual_report import capture


def reject(d):
    try:
        capture(d)
    except ValueError:
        return
    raise AssertionError('accepted bad trace')


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    (d/'exit').write_text('0')
    lines = ['CDSP session rc=0x0']
    seq = 0
    for i,case in enumerate(('control','code','control')):
        for pc in (291,292,296):
            for pf in (0,1):
                count = 2 if pf else 4
                end = 4096+8192*count-64
                lines.append(f'vtcm {i} {pc} {pf} {seq} 8388608 4096 8192 {count} {end} 7 {2**count-1} {7-count}')
                lines.append(f'trace pc={pc} op={1 if pc==292 else 2} M={64 if pf else 1} width=1536')
                seq += 1
                src, = Path('local/trace').glob(f'{case}-*/pc{pc}-{pf}.bin')
                (d/f'run{i}-pc{pc}-{pf}.bin').write_bytes(src.read_bytes())
    log = '\n'.join(lines)
    (d/'out').write_text(log)
    report = subprocess.check_output([sys.executable,'scripts/residual_report.py',d],text=True)
    rows = list(csv.DictReader(StringIO(report)))
    assert len(rows)==6
    for row in rows:
        assert float(row['l2_given_pc292'])<0.1
        if int(row['prefill']):
            assert int(row['norm_changed'])>0 and float(row['l2_from_pc291'])>100
        else:
            assert float(row['norm_peak'])<1e-5
    for bad in ('\n'.join(lines[:-2]),log.replace('vtcm 0 296','vtcm 0 292',1),
                log.replace('trace pc=296','trace pc=295',1)):
        (d/'out').write_text(bad)
        reject(d)
    (d/'out').write_text(log)
    target = d/'run2-pc296-1.bin'
    target.write_bytes((d/'run1-pc296-1.bin').read_bytes())
    reject(d)
    target.write_bytes(b'bad')
    reject(d)
    print('Synthetic mailbox with unpatched control/code/control vectors')
    print(report,end='')
    print('Five malformed cases rejected')
