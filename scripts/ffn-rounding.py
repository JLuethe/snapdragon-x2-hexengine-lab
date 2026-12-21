"""Block 26 first-row replay using the half-rounding order tested on Q projections."""
import csv
from pathlib import Path
import sys
from address_budget import read as image_header
from norm26 import rounded
from replay import GGUFReader, np, quant, norm


def half(x):
    return x.astype('f2').astype('f4')


def matrices(model, role):
    name = f'blk.26.ffn_{role}.weight'
    w = model.load_f32(name)
    kind, codes, params = model.codes(name)
    if kind not in (12,14):
        raise ValueError('expected Q4_K or Q6_K')
    groups = 8 if kind == 12 else 16
    q = codes.reshape(len(w),-1,groups,256//groups).astype('f4')
    scale = params['d'].view('<f2').astype('f4')[:,:,None,None]*params['sc'][...,None]
    if kind == 12:
        minimum = params['dmin'].view('<f2').astype('f4')[:,:,None,None]*params['m'][...,None]
    else:
        q -= 32
        minimum = np.float32(0)
    if not np.array_equal((q*scale-minimum).reshape(w.shape),w):
        raise ValueError('decode mismatch')
    rounded = half(half(q*half(scale))-half(minimum)).reshape(w.shape)
    print(role,kind,w.shape,file=sys.stderr)
    return w,rounded


def normalized(row, gain, eps):
    sums = np.zeros(32,dtype='f4')
    for v in row.reshape(-1,32):
        sums += v*v
    for offset in (16,8,4,2,1):
        sums += np.roll(sums,-offset)
    inv = np.float32(1)/np.sqrt(sums[0]/np.float32(row.size)+eps)
    return row*inv*gain


def predict(weights,x,residual,mode):
    gate,up,down = weights
    tiled = mode not in ('float','gemv')
    wi = int(tiled and mode != 'tiles_only')
    if mode=='gemv':
        x = quant(x)
    elif mode in ('after_tile','before_tile','swap_norm','swap_skip'):
        x = half(rounded(x))
    g = gate[wi]@x
    u = up[wi]@x
    if tiled:
        g,u = half(g),half(u)
    # Only the first row survives in the archive. The real guard uses a pair.
    bound = abs(g).max()*abs(u).max()
    scale = np.float32(1)
    while tiled and bound*scale > 4096:
        scale *= np.float32(0.5)
    h = (g/(1+np.exp(np.clip(-g,-80,80))))*u
    if mode=='gemv':
        h = quant(h)
    if tiled:
        h = half(h*scale)
    y = down[wi]@h
    if tiled:
        y = half(y)/scale
    if not np.isfinite(y).all():
        raise ValueError('invalid projection')
    return residual+y,scale


def read(case,pc,phase):
    path, = Path('local/trace').glob(f'{case}-*/pc{pc}-{phase}.bin')
    row = np.fromfile(path,dtype='<f4')
    if row.shape!=(1536,) or not np.isfinite(row).all():
        raise ValueError('invalid row')
    return row


if __name__=='__main__':
    np.seterr(over='raise',invalid='raise')
    model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    header,_ = image_header(Path('local/q25/model.hex2'))
    eps = np.float32(header[10])
    gain = model.load_f32('blk.26.ffn_norm.weight').ravel()
    weights = [matrices(model,role) for role in ('gate','up','down')]
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('history input mode scale l2_gemv l2_hmx l2_float'.split())
    for case in ('control','prose','code'):
        refs = [read(case,296,p) for p in (0,1)]
        for p in (0,1):
            x,residual = read(case,292,p),read(case,291,p)
            if p and not np.array_equal(x,half(x)):
                raise ValueError('expected a half tile')
            modes = ['float','gemv','tiles_only','tiles_weights']
            pre = normalized(residual,gain,eps)
            if p:
                if not np.array_equal(half(pre),x):
                    raise ValueError('normalization replay mismatch')
                modes.extend(['after_tile','swap_norm','swap_skip'])
            modes.append('before_tile')
            for mode in modes:
                source = pre if mode in ('before_tile','swap_skip') else x
                skip = residual
                if mode=='swap_norm':
                    source = normalized(read(case,291,0),gain,eps)
                if mode=='swap_skip':
                    skip = read(case,291,0)
                y,scale = predict(weights,source,skip,mode)
                if mode=='float':
                    baseline = y
                out.writerow([case,p,mode,scale,*[norm(y-v) for v in (*refs,baseline)]])
