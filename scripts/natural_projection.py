"""Compare CPU arithmetic proxies on identical recorded rows. No DSP execution."""
from matched_precision import variants,half
from query_layers import projection
from replay import GGUFReader,np
from pathlib import Path
import csv
import sys


def quant(x):
    g=x.reshape(-1,256).astype('f4')
    scale=abs(g).max(axis=1,keepdims=True)/np.float32(127)
    inv=np.divide(1.,scale,out=np.zeros_like(scale),where=scale>0)
    f=g*inv
    q=np.trunc(f+np.copysign(np.float32(.5),f))
    if abs(q).max()>127:
        raise ValueError('activation range')
    return (q*scale).reshape(x.shape)


def natural():
    data=[]
    for case in ('control','prose','code'):
        f,=Path('local/trace').glob(case+'-286,*/pc286-1.bin')
        data.append(np.fromfile(f,dtype='<f4'))
    x=np.stack(data)
    if x.shape!=(3,1536) or not np.isfinite(x).all() or not np.array_equal(half(x),x):
        raise ValueError('bad inputs')
    return x


def compute(w,bias,x):
    ref=projection(x,w['fp32'])+bias
    # Isolate activation quantization. Keep the reduction in FP64 on this path.
    q8=projection(quant(x),w['fp32'])+bias
    rounded=half(projection(x,w['separate16']).astype('f4'))+bias
    precise=np.stack([np.sum(w['fp32']*row,axis=1,dtype='f4') for row in x])+bias
    return ref,q8,rounded,precise


def losses(ref,*outputs):
    power=np.sum(ref**2,axis=1)
    values=np.stack([np.sum((y-ref)**2,axis=1)/power for y in outputs],axis=1)
    if not np.isfinite(values).all() or (power<=0).any():
        raise ValueError('nonfinite projection')
    return values


def screen(model,x):
    for block in range(28):
        w=dict(variants(model,block))
        bias=model.load_f32(f'blk.{block}.attn_q.bias').ravel()
        for prefix in (range(1,7) if block==0 else (6,)):
            src=x.copy()
            src[:,prefix*256:]=0
            for i,row in enumerate(losses(*compute(w,bias,src))):
                yield block,prefix,i,*row


def check(model,folder,prefix,block=0):
    from vtcm_report import parse
    if not 1<=prefix<=6 or (folder/'exit').read_text().strip()!='0':
        raise ValueError('invalid prefix or run')
    if not 0<=block<28:
        raise ValueError('invalid block')
    pc=11*block
    parse((folder/'out').read_text(),pc)
    x=natural()[[0,1,0]]
    x[:,prefix*256:]=0
    w=dict(variants(model,block))
    bias=model.load_f32(f'blk.{block}.attn_q.bias').ravel()
    ref,q8,rounded,_=compute(w,bias,x)
    for phase,proxy in enumerate((q8,rounded)):
        outputs=[]
        for i,row in enumerate(x):
            if row.tobytes()!=(folder/f'run{i}-pc{pc}-{phase}.bin').read_bytes():
                raise ValueError('input mismatch')
            outputs.append(np.fromfile(folder/f'run{i}-pc{pc+1}-{phase}.bin','<f4'))
        y=np.stack(outputs)
        if y.shape!=ref.shape or not np.array_equal(y[0],y[2]) or np.array_equal(y[0],y[1]):
            raise ValueError('invalid response')
        for i,row in enumerate(losses(ref,y,proxy)):
            yield phase,prefix,i,*row,float(abs(y[i]-proxy[i]).max())


if __name__=='__main__':
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    out=csv.writer(sys.stdout,lineterminator='\n')
    if len(sys.argv)==1:
        out.writerow('block prefix row q8 staged fp32'.split())
        out.writerows(screen(model,natural()))
    else:
        out.writerow('prefill prefix row measured proxy peak_gap'.split())
        out.writerows(check(model,Path(sys.argv[1]),int(sys.argv[2])))
