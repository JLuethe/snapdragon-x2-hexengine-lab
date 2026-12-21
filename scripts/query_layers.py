"""CPU-only screening on identical input rows. No per-layer device inference."""
import csv
from pathlib import Path
import sys
from matched_precision import variants, half
from matched_report import lane
from replay import GGUFReader, np


def inputs(root):
    rows=[lane(0)]
    for i in range(3):
        rows.append(np.fromfile(root/f'run{i}-pc0-1.bin',dtype='<f4'))
    for case in ('control','prose','code'):
        d,=Path('local/trace').glob(case+'-286,*')
        rows.append(np.fromfile(d/'pc286-1.bin',dtype='<f4'))
    x=np.stack(rows)
    if x.shape!=(7,1536) or not np.isfinite(x).all() or not np.array_equal(x,half(x)):
        raise ValueError('invalid recorded rows')
    return x


def projection(inputs,weights):
    # Explicit bounded FP64 reductions avoid the local BLAS matrix dispatch.
    result=np.empty((len(inputs),len(weights)),dtype='f8')
    for j in range(0,len(weights),64):
        tile=weights[j:j+64].astype('f8')
        for i,row in enumerate(inputs):
            result[i,j:j+len(tile)]=np.sum(tile*row,axis=1,dtype='f8')
    return result


def screen(root,model):
    if (root/'exit').read_text().strip()!='0':
        raise ValueError('incomplete trace')
    x=inputs(root).astype('f8')
    for block in range(28):
        name=f'blk.{block}.attn_q.weight'
        if model.t[name][1]!=12:
            raise ValueError('expected Q4_K')
        bias=model.load_f32(f'blk.{block}.attn_q.bias').ravel()
        matrices=dict(variants(model,block))
        ref=projection(x,matrices['fp32'])
        rounded=projection(x,matrices['separate16'])
        base=half(rounded.astype('f4'))+bias
        for i in range(len(x)):
            target=ref[i]+bias
            power=np.sum(target*target)
            if not power>0:
                raise ValueError('empty projection')
            def nmse(y):
                diff=y-target
                return np.sum(diff*diff)/power
            stored=half(ref[i].astype('f4'))+bias
            yield block,i,nmse(base[i]),nmse(stored),nmse(rounded[i]+bias)


if __name__=='__main__':
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    rows=list(screen(Path(sys.argv[1]),model))
    errors=np.array(rows)[:,2:].reshape(28,7,3)
    if not np.isfinite(errors).all():
        raise ValueError('nonfinite replay')
    order=errors[:,:4,0].mean(axis=1).argsort()[::-1]
    print('top four by first four rows',order[:4],file=sys.stderr)
    for label,layers in [('selected',order[:4]),('others',order[4:]),('all',order)]:
        print(label,'last three mean NMSE',errors[layers,4:].mean(axis=(0,1)),file=sys.stderr)
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('block row staged_nmse full_weight_nmse full_output_nmse'.split())
    out.writerows(rows)
