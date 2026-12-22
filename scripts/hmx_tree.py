"""Screen reduction and rounding hypotheses on verified block-zero DSP captures."""
import csv
from pathlib import Path
import sys
from matched_precision import variants, half
from matched_report import lane, verify
from replay import np, GGUFReader


def tree(x, bits, interleave):
    if interleave:
        x=x.reshape(1536,48,32).transpose(0,2,1).reshape(1536,1536)
    while x.shape[1]>1:
        pairs=x.shape[1]//2
        partial=x[:,:2*pairs:2]+x[:,1:2*pairs:2]
        if bits<23:
            partial.view('u4')[:] &= np.uint32(0xffffffff << (23-bits) & 0xffffffff)
        x=np.concatenate((partial,x[:,-1:]),axis=1) if x.shape[1]%2 else partial
    return x[:,0]


def alternatives(w,x):
    prod=w*x
    for grouped in (False,True):
        for bits in (23,21,19,17,15,13,11):
            yield ('strided' if grouped else 'linear')+str(bits),tree(prod,bits,grouped)
    yield 'half_product',tree(half(prod),23,False)
    for fused in (False,True):
        acc=np.zeros(1536,dtype='f4')
        for term in prod.T:
            acc=half(acc+(term if fused else half(term)))
        yield ('half_fma' if fused else 'half_mul_add'),acc


def sweep(folder,model):
    bias=model.load_f32('blk.0.attn_q.bias').ravel()
    verify(folder,model.load_f32('blk.0.attn_q.weight'),bias)
    w=next(w for name,w in variants(model) if name=='separate16')
    for i in range(2):
        live=np.fromfile(folder/f'run{i}-pc1-1.bin',dtype='<f4')
        for name,dot in alternatives(w,lane(i)):
            for bias_mode,y in [('float_bias',half(dot)+bias),('half_bias',half(dot)+half(bias)),
                                ('early_bias',half(dot+bias))]:
                if not np.isfinite(y).all():
                    raise ValueError('nonfinite result')
                delta=abs(y.astype('f8')-live)
                yield i,name,bias_mode,int(np.count_nonzero(delta)),float(delta.max()),float(np.sum(delta**2))


if __name__=='__main__':
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('input reduction store changed peak sse'.split())
    out.writerows(sweep(Path(sys.argv[1]),model))
