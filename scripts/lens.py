"""Project each recorded first-row residual through the same final normalization and INT8 head."""
import csv
from pathlib import Path
import sys

from address_budget import read
from replay import GGUFReader, np

image=Path('local/q25/model.hex2')
header,_=read(image)
dim,vocab,eps,offset,sc,padded=(header[k] for k in (3,8,10,18,23,25))
assert (dim,vocab,padded)==(1536,151936,151936)
model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
gain=model.load_f32('output_norm.weight').ravel()
head=np.memmap(image,dtype=np.int8,mode='r',offset=offset,shape=(padded//16,dim//4,16,4))
scale=np.memmap(image,dtype='<f4',mode='r',offset=offset+sc,shape=(padded,))
rows=[]
labels=[]
for case in ('control','prose','code'):
    folder,=Path('local/trace').glob(f'{case}-*/pc10-0.bin')
    ids=(folder.parent/'input.ids').read_text().split()
    layers=range(28) if case=='control' else (0,1,2,25,26,27)
    for pc in [11*i+10 for i in layers]+[308]:
        labels.append((case,pc//11 if pc!=308 else 'saved_final_norm'))
        for path in (0,1):
            f,=Path('local/trace').glob(f'{case}-*/pc{pc}-{path}.bin')
            assert (f.parent/'input.ids').read_text().split()==ids
            x=np.fromfile(f,dtype='<f4')
            assert x.shape==(dim,) and np.isfinite(x).all()
            if pc!=308:
                x=(x/np.sqrt(np.mean(x*x)+np.float32(eps)))*gain
            rows.append(x)
x=np.array(rows,dtype=np.float32)
def quant(x):
    peak=np.max(abs(x),axis=1,keepdims=True)
    inv=np.divide(np.float32(127),peak,out=np.zeros_like(peak),where=peak>0)
    return np.rint(x*inv).clip(-127,127),peak/np.float32(127)
a,s=quant(x)
b,t=quant(x-s*a)
q=np.concatenate((a,b))
scores=np.empty((len(rows),vocab),dtype=np.float32)
for i in range(0,vocab,2048):
    w=head[i//16:(i+2048)//16].transpose(0,2,1,3).reshape(-1,dim).astype('f4')
    # Each 768-term partial is below 2^24. Sum integer halves without FP32 rounding.
    dot=sum((q[:,j:j+768]@w[:,j:j+768].T).astype('i4') for j in (0,768))
    u,v=np.split(dot.astype('f4'),2)
    scores[:,i:i+len(w)]=(s*u+t*v)*scale[i:i+len(w)]
assert np.isfinite(scores).all()
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('case residual gemv_id hmx_id gemv_margin hmx_margin'.split())
for idx,(a,b) in enumerate(scores.reshape(-1,2,vocab)):
    def gap(x):
        r=np.partition(x,-2)
        return r[-1]-r[-2]
    if labels[idx][1]=='saved_final_norm':
        assert np.array_equal(scores[2*idx-2:2*idx].argmax(1),scores[2*idx:2*idx+2].argmax(1))
    out.writerow([*labels[idx],a.argmax(),b.argmax(),gap(a),gap(b)])
