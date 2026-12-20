"""Verify diagnostic positions against paired full-vocabulary INT8 head captures."""
import re
from pathlib import Path
import numpy as np

logs=Path('local/pf-detail/logs')
for case,model,fixture,width in [('llama','llama','control',128256),('q25','q25','control',151936),
                                 ('later','llama','prose',128256),('off','q25','control',151936)]:
    base=Path('local/windows')/model/fixture
    text=(logs/(case+'.log')).read_text()
    previous=(base/'device.log').read_text()
    def summary(log):
        line,=[s for s in log.splitlines() if 'argmax agree' in s]
        return line
    assert summary(previous)==summary(text)
    heads=[]
    for file in ('hmx.bin','gemv.bin'):
        rows=np.memmap(base/file,dtype='<f4',mode='r').reshape(-1,width)
        assert np.isfinite(rows).all()
        heads.append(rows.argmax(axis=1))
    a,b=heads
    diff=np.flatnonzero(a!=b)
    assert f'argmax agree {len(a)-len(diff)}/{len(a)}' in text
    if case=='off':
        assert 'row 0 cosine' not in text
    elif diff.size:
        i=diff[0]
        assert f'first INT8-head disagreement at row {i} (HMX {a[i]}, GEMV {b[i]})' in text
    else:
        assert 'no INT8-head disagreement' in text
    peak=float(re.search(r'Sampled peak ([\d.]+)',text)[1])
    assert peak<75
    print(case,len(a),len(diff),int(diff[0]) if diff.size else None,peak)
