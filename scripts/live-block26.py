"""Compare selective and archived first-row HMX with the same GEMV reference."""
from pathlib import Path
import csv
import sys

from residual_report import capture, np

live = capture(Path(sys.argv[1]))
writer = csv.writer(sys.stdout,lineterminator='\n')
writer.writerow(['pc','baseline_l2_to_gemv','selective_l2_to_gemv','hmx_changed'])
for pc in (291,292,296):
    original = []
    for phase in (0,1):
        path, = Path('local/trace').glob(f'control-*/pc{pc}-{phase}.bin')
        original.append(np.fromfile(path,dtype='<f4'))
    if original[0].tobytes()!=live[0,pc,0].tobytes():
        raise ValueError(f'GEMV changed at {pc}')
    if pc==291 and original[1].tobytes()!=live[0,pc,1].tobytes():
        raise ValueError('different incoming residual')
    y=live[0,pc,1]
    ref=original[0].astype('f8')
    writer.writerow([pc,np.linalg.norm(original[1]-ref),np.linalg.norm(y-ref),np.count_nonzero(original[1]!=y)])
