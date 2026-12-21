"""Screen accumulation hypotheses with fixed staged weights and output rounding."""
import csv
from pathlib import Path
import sys
from matched_precision import variants, half
from matched_report import lane, verify
from replay import np, GGUFReader


def simulate(products, width, mode):
    groups=products.reshape(1536,-1,width)
    if mode=='fp32':
        return groups.sum(axis=2,dtype='f4').sum(axis=1,dtype='f4')
    subtotal=groups.sum(axis=2,dtype='f8')
    if mode=='round_groups':
        return half(subtotal).sum(axis=1,dtype='f4')
    if mode=='round_running':
        total=np.zeros(1536,dtype='f4')
        for partial in subtotal.T:
            total=half(total+partial)
        return total
    raise ValueError(mode)


def sweep(folder,model):
    bias=model.load_f32('blk.0.attn_q.bias').ravel()
    verify(folder,model.load_f32('blk.0.attn_q.weight'),bias)
    w=next(w for name,w in variants(model) if name=='separate16')
    for i in range(2):
        products=w*lane(i)
        live=np.fromfile(folder/f'run{i}-pc1-1.bin',dtype='<f4')
        for width in (16,32,64,128,256,512,1536):
            for mode in ('fp32','round_groups','round_running'):
                out=half(simulate(products,width,mode))+bias
                if not np.isfinite(out).all():
                    raise ValueError('nonfinite simulation')
                delta=out.astype('f8')-live
                yield i,width,mode,int(np.count_nonzero(delta)),float(abs(delta).max()),float(np.linalg.norm(delta))


if __name__=='__main__':
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    rows=list(sweep(Path(sys.argv[1]),model))
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('input width mode mismatches peak_live l2_live'.split())
    out.writerows(rows)
