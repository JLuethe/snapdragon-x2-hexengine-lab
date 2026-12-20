"""Summarize first-row DSP differences at the pinned Qwen2.5 instructions."""
from pathlib import Path
import json
import re
import sys
import numpy as np

def compare(folder):
    case,pcs=folder.name.split('-')
    log=(folder/'device.log').read_text()
    assert 'HEX2_CPU_FRAC=0.000' in log
    peak=float(re.search(r'Sampled peak ([\d.]+)',log)[1])
    labels=['attention norm','query','key','value','attention','attention residual',
            'FFN norm',None,None,None,'FFN residual']
    for pc in map(int,pcs.split(',')):
        op=[1,2,2,2,3,2,1,None,None,None,2][pc%11]
        width=256 if pc%11 in (2,3) else 1536
        assert 0<=pc<=308 and op is not None
        for m in (1,64):
            assert f'trace pc={pc} op={op} M={m} width={width}' in log
        a,b=[np.fromfile(folder/f'pc{pc}-{i}.bin',dtype='<f4').astype(float) for i in range(2)]
        assert a.size==b.size==width and np.isfinite([a,b]).all()
        norm=np.linalg.norm
        yield dict(case=case,pc=pc,layer=pc//11,stage='output norm' if pc==308 else labels[pc%11],
                   peak=peak,cos=float(a@b/(norm(a)*norm(b))),relative=float(norm(a-b)/norm(a)),
                   max_diff=float(abs(a-b).max()),gemv_norm=float(norm(a)),hmx_norm=float(norm(b)))

if __name__=='__main__':
    rows=[r for f in sys.argv[1:] for r in compare(Path(f))]
    print(json.dumps(rows,allow_nan=False,indent=2))
