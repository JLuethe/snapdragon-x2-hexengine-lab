"""Replay six layer 26 inputs independently. Never modify the device runtime."""
import csv
from itertools import product
from pathlib import Path
import sys

from accumulation import GGUFReader, mv, np, norm, quant


def codec(x, mode):
    if mode == 'fp32':
        return x
    if mode == 'q8':
        return quant(x)
    data = x.reshape(-1, 256)
    scale = np.max(np.abs(data), axis=1, keepdims=True)/127
    codes = np.floor(abs(data)/np.where(scale > 0, scale, 1) + .5)
    if mode == 'half_scale':
        scale = scale.astype('f2').astype('f4')
    elif mode == 'clip96':
        codes = np.minimum(codes, 96)
    else:
        raise ValueError(mode)
    return (np.copysign(codes, data)*scale).ravel()


def test():
    x = np.zeros(256, 'f4')
    for mode in ['fp32','q8','clip96','half_scale']:
        np.testing.assert_array_equal(codec(x, mode), x)
    x[:6] = [127,-127,.5,-.5,1.5,-1.5]
    np.testing.assert_array_equal(codec(x,'q8')[:6], [127,-127,1,-1,2,-2])
    np.testing.assert_array_equal(codec(x,'clip96')[:2], [96,-96])
    np.testing.assert_array_equal(codec(x,'half_scale'), quant(x))
    x *= 8192  # representable FP16 scale, maximum absolute input 1,040,384
    for mode in ("q8","half_scale","clip96"):
        y = codec(x, mode)
        assert np.isfinite(y).all()
        limit = 96 if mode == "clip96" else 127
        np.testing.assert_array_equal(y[:6], np.array([limit,-limit,1,-1,2,-2])*8192)


def main():
    test()
    model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    gate, up, down = [np.ascontiguousarray(model.load_f32('blk.26.ffn_'+name+'.weight'), dtype='f4')
                      for name in ('gate','up','down')]
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('prompt source gate up down round32 L2_fp32 L2_device L2_quant'.split())
    for case in ('control','prose','code'):
        for i, path in enumerate(('gemv','hmx')):
            def read(pc):
                p, = Path('local/trace').glob(f'{case}-*/pc{pc}-{i}.bin')
                return np.fromfile(p, dtype='<f4')
            residual, x, observed = map(read, (291,292,296))
            assert len(residual) == len(x) == len(observed) == down.shape[0]
            def run(a,b,c,low):
                g = mv(gate, codec(x,a), low in ('both','first'))
                u = mv(up, codec(x,b), low in ('both','first'))
                h = (g/(1+np.exp(np.clip(-g,-80,80))))*u
                return residual + mv(down, codec(h,c), low in ('both','last'))
            ref = run(*['fp32']*3, 'none')
            baseline = run(*['q8']*3, 'none')
            combos = list(product(('fp32','q8'), repeat=3))
            for mode in ('half_scale','clip96'):
                for k in range(3):
                    row = ['q8']*3
                    row[k] = mode
                    combos.append(row)
            for a,b,c in combos:
                for low in (['none','first','last','both'] if a==b==c=='q8' else ['none']):
                    y = run(a,b,c,low)
                    out.writerow([case,path,a,b,c,low,*[float(norm(y-t)) for t in (ref,observed,baseline)]])


if __name__ == '__main__':
    main()
