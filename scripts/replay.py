"""Replay the first position through Qwen2.5 block 26 with controlled rounding."""
from pathlib import Path
import json
import sys
import numpy as np

sys.path.insert(0, str(Path('local/upstream/tools').resolve()))
from hex2_compile import GGUFReader

norm = np.linalg.norm

def quant(x):
    a = x.reshape(-1,256)
    d = abs(a).max(axis=1,keepdims=True)/127
    q = np.floor(abs(a)/np.where(d>0,d,1)+0.5)
    return (np.copysign(q,a)*d).ravel()

def replay(model):
    weights = []
    for name in ('gate','up','down'):
        tensor = f'blk.26.ffn_{name}.weight'
        assert model.t[tensor][1] in (12,14)
        weights.append(model.load_f32(tensor))
    gate, up, down = weights
    for case in ('control','prose','code'):
        def read(pc,pf):
            path,=Path('local/trace').glob(f'{case}-*/pc{pc}-{pf}.bin')
            return np.fromfile(path,dtype='<f4')
        actual = [read(296,i) for i in range(2)]
        for i in range(2):
            residual, x = read(291,i),read(292,i)
            predicted = {}
            for mode in ('float','input','down','both'):
                a = quant(x) if mode in ('input','both') else x
                g = gate @ a
                h = (g/(1+np.exp(np.clip(-g,-80,80))))*(up@a)
                predicted[mode] = residual + down @ (quant(h) if mode in ('down','both') else h)
            dist = lambda a,b: float(norm(a-b))
            yield dict(case=case,input_path=('gemv','hmx')[i],
                       residual_norm=float(norm(residual)),output_norm=float(norm(actual[i])),
                       cancellation=float(norm(residual)/norm(actual[i])),
                       observed_distance=dist(*actual),
                       projection_norm=float(norm(actual[i]-residual)),
                       replay={k:dict(distance_to_gemv=dist(v,actual[0]),distance_to_hmx=dist(v,actual[1]),
                                      change_from_float=dist(v,predicted['float'])) for k,v in predicted.items()})

if __name__=='__main__':
    model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    print(json.dumps(list(replay(model)),indent=2,allow_nan=False))
