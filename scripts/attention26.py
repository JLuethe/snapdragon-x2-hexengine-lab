"""CPU precision ablation on synthetic histories made of captured block 26 residuals."""
import csv
from pathlib import Path
import sys

from address_budget import read
from matched_precision import half
from query_layers import projection
from replay import GGUFReader, np

STAGES=('norm','q','k','v','key_cache','value_cache','scores','output')
CASES=('control','prose','code')


def load_weights(model, name):
    key=f'blk.26.attn_{name}.weight'
    w=model.load_f32(key)
    if model.t[key][1]!=12:
        raise ValueError('requires Q4_K')
    _,codes,params=model.codes(key)
    codes=codes.reshape(len(w),6,8,32).astype('f4')
    scale=params['d'].view('<f2').astype('f4')[:,:,None,None]*params['sc'][...,None]
    minimum=params['dmin'].view('<f2').astype('f4')[:,:,None,None]*params['m'][...,None]
    if not np.array_equal(w,(scale*codes-minimum).reshape(w.shape)):
        raise ValueError('weight unpack')
    staged=half(half(half(scale)*codes)-half(minimum)).reshape(w.shape)
    bias=0 if name=='output' else model.load_f32(f'blk.26.attn_{name}.bias').ravel()
    return w,staged,bias


def rotate(x,theta):
    a,b=np.split(x,2,axis=-1)
    angles=np.arange(len(x))[:,None,None]*theta**(-np.arange(a.shape[-1])/a.shape[-1])
    c,s=np.cos(angles),np.sin(angles)
    return np.concatenate([a*c-b*s,b*c+a*s],axis=-1)


def store(x,mode):
    if mode=='ref':
        return x
    if mode=='half':
        return half(x)
    if mode!='q8':
        raise ValueError(mode)
    g=x.astype('f4').reshape(-1,32)
    peak=abs(g).max(axis=1,keepdims=True)
    inv=np.divide(127.,peak,out=np.zeros_like(peak),where=peak>1e-7)
    codes=np.clip(np.copysign(np.floor(abs(g*inv)+.5),g),-127,127)
    return (codes*half(peak/127)).reshape(x.shape)


def simulate(rows,weights,gain,eps,theta,high,reference=False):
    x=rows/np.sqrt(np.mean(rows*rows,axis=1,keepdims=True)+eps)*gain
    if 'norm' not in high:
        x=half(x)
    def mat(name,data):
        full,staged,bias=weights[name]
        if reference:
            return projection(data,full)+bias
        w=full if name in high else staged
        y=np.stack([np.sum(w*r.astype('f4'),axis=1,dtype='f4') for r in data])
        return (y if name in high else half(y))+bias
    q=rotate(mat('q',x).reshape(-1,12,128),theta)
    k=rotate(mat('k',x).reshape(-1,2,128),theta)
    v=mat('v',x).reshape(-1,2,128)
    def memory(t,op):
        return np.repeat(store(t,'ref' if reference else 'half' if op in high else 'q8'),6,axis=1)
    k=memory(k,'key_cache')
    v=memory(v,'value_cache')
    # Only the last query can see all history rows.
    scores=np.sum(q[-1]*k,axis=-1)/np.sqrt(128.)
    if 'scores' not in high:
        scores=half(scores)
    p=np.exp(scores-scores.max(axis=0))
    p/=p.sum(axis=0)
    if 'scores' not in high:
        p=half(p)
    attention=np.sum(p[:,:,None]*v,axis=0).reshape(1,1536)
    result=mat('output',attention)[0]
    if not np.isfinite(result).all():
        raise ValueError('nonfinite projection')
    return result


def sweep(pc=285):
    h,_=read(Path('local/q25/model.hex2'))
    if h[3]!=1536 or h[5:8]!=(12,2,128):
        raise ValueError('unexpected GQA geometry')
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    weights={n:load_weights(model,n) for n in ('q','k','v','output')}
    gain=model.load_f32('blk.26.attn_norm.weight').ravel()
    rows=[]
    for case in CASES:
        p,=Path('local/trace').glob(f'{case}-*/pc{pc}-0.bin')
        rows.append(np.fromfile(p,'<f4'))
    x=np.stack(rows).astype('f8')
    if x.shape!=(3,1536) or not np.isfinite(x).all():
        raise ValueError('invalid trace')
    modes={'baseline':(),**{s:(s,) for s in STAGES},'kv':STAGES[4:6],
           'qkv':STAGES[1:4],'full':STAGES}
    for i,case in enumerate(CASES):
        args=(np.roll(x,2-i,axis=0),weights,gain,h[10],h[11])
        ref=simulate(*args,STAGES,True)
        for mode,high in modes.items():
            delta=simulate(*args,high)-ref
            yield case,mode,float(np.sum(delta**2)/np.sum(ref**2)),float(abs(delta).max())


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('last_row mode nmse peak'.split())
    out.writerows(sweep(int(sys.argv[1]) if len(sys.argv)>1 else 285))
