"""Model FP16 conversions separately on a verified matched-input A/B/A capture."""
import csv
from pathlib import Path
import sys
from matched_report import verify, lane
from replay import GGUFReader, np


def half(x):
    return x.astype('f2').astype('f4')


def variants(model, block=0):
    name=f'blk.{block}.attn_q.weight'
    w=model.load_f32(name)
    _,codes,params=model.codes(name)
    codes=codes.reshape(1536,6,8,32).astype('f4')
    scale=params['d'].view('<f2').astype('f4')[:,:,None,None]*params['sc'][...,None]
    minimum=params['dmin'].view('<f2').astype('f4')[:,:,None,None]*params['m'][...,None]
    if not np.array_equal(w,(scale*codes-minimum).reshape(w.shape)):
        raise ValueError('dequantization mismatch')
    yield 'fp32',w
    yield 'weight16',half(w)
    product=half(scale)*codes
    yield 'staged16',half(product-half(minimum)).reshape(w.shape)
    yield 'separate16',half(half(product)-half(minimum)).reshape(w.shape)


def compare(folder,model):
    bias=model.load_f32('blk.0.attn_q.bias').ravel()
    w=model.load_f32('blk.0.attn_q.weight')
    verify(folder,w,bias)
    for name,weights in variants(model):
        for i in (0,1):
            x=lane(i)
            # All products are exactly representable in binary64 for this fixture.
            exact=(weights.astype('f8')@x.astype('f8')).astype('f4')
            reference=w.astype('f8')@x.astype('f8')+bias
            live=np.fromfile(folder/f'run{i}-pc1-1.bin',dtype='<f4')
            for store,output in [('fp32',exact+bias),('before_bias',half(exact)+bias),
                                 ('after_bias',half(exact+bias))]:
                if not np.isfinite(output).all():
                    raise ValueError('nonfinite replay')
                residual=output.astype('f8')-live
                yield [i,name,store,int(np.count_nonzero(residual)),float(abs(residual).max()),
                       float(np.linalg.norm(residual)),float(np.linalg.norm(output-reference)),
                       float(np.linalg.norm(live-reference))]


if __name__=='__main__':
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    rows=list(compare(Path(sys.argv[1]),model))
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('input weights store mismatches peak_live l2_live l2_ref hardware_l2_ref'.split())
    out.writerows(rows)
