"""Controlled CPU replays on layer-zero b12973 tensors. No hardware emulation claim."""
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path('local/upstream/tools').resolve()))
from hex2_compile import GGUFReader

root=Path('local/cpu-rows')
def load(key):
    return np.fromfile(root/key,dtype='<f4')

def rel(a,b):
    d=np.linalg.norm(a.astype(float)-b)/np.linalg.norm(a.astype(float))
    assert np.isfinite(d)
    return float(d)

def half(x):
    return x.astype('f2').astype('f4')

def q8(x):
    # Simulate symmetric blocks. Ignore device-specific tie handling.
    blocks=x.reshape(-1,32)
    scale=abs(blocks).max(axis=1,keepdims=True)/127
    return (np.rint(blocks/np.where(scale==0,1,scale))*half(scale)).reshape(x.shape)

def attention(q,k,v,acc,prescale=False):
    # Sequential reductions with rounded FP16 inputs. Keep softmax in FP32.
    scale=np.sqrt(np.float32(128))
    if prescale:
        q=q/scale
    logits=np.zeros(k.shape[:2],dtype=acc)
    for j in range(128):
        logits+=(k[:,:,j]*q[:,j]).astype(acc)
    if not np.isfinite(logits).all():
        raise FloatingPointError('nonfinite score')
    s=logits.astype('f4')/(1 if prescale else scale)
    p=np.exp(s-s.max(axis=0))
    p/=p.sum(axis=0)
    out=np.zeros(q.shape,dtype=acc)
    for i,w in enumerate(p):
        out+=(v[i]*w[:,None]).astype(acc)
    return out.astype('f4')

q,k,v=[load(key+'cur-0 (reshaped)').reshape(64,-1,128) for key in 'QKV']
assert q.shape==(64,12,128) and k.shape==v.shape==(64,2,128)
# Qwen2.5 uses split-half RoPE. The reshaped values are before rotation.
def rotate(x):
    freq=1e6**(-np.arange(0,128,2)/128)
    theta=np.arange(len(x))[:,None,None]*freq
    a,b=np.split(x,2,axis=-1)
    return np.concatenate((a*np.cos(theta)-b*np.sin(theta),a*np.sin(theta)+b*np.cos(theta)),axis=-1).astype('f4')

q=rotate(q)[-1]
k=np.repeat(rotate(k),6,axis=1)
v=np.repeat(v,6,axis=1)
ref=attention(q,k,v,'f4')
fp=attention(half(q),half(k),half(v),'f4')
try:
    with np.errstate(over='raise',invalid='raise'):
        attention(half(q),half(k),half(v),'f2')
    overflow=False
except FloatingPointError:
    overflow=True
low=attention(half(q),half(k),half(v),'f2',True)
fp_scaled=attention(half(q),half(k),half(v),'f4',True)
out={'attention':dict(fp16_inputs=rel(ref,fp),fp16_prescaled_reduction=rel(fp_scaled,low),unscaled_fp16_overflow=overflow,
                      q8_kv=rel(ref,attention(q,q8(k),q8(v),'f4')),
                      q8_k=rel(ref,attention(q,q8(k),v,'f4')),q8_v=rel(ref,attention(q,k,q8(v),'f4')))}
model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
for i in (0,26):
    x=load(f'ffn_inp-{i}')
    w=model.load_f32(f'blk.{i}.ffn_norm.weight').reshape(-1)
    def rms(x):
        return x/np.sqrt(np.mean(x*x)+np.float32(1e-6))*w
    y=rms(x)
    z=rms(half(x))
    # Base the narrow reduction on scaled values so squaring cannot overflow.
    a=half(x)/abs(half(x)).max()
    inv=np.float32(1)/np.sqrt(np.float32(np.mean(a.astype('f2')**2,dtype='f2'))+np.float32(1e-6/abs(half(x)).max()**2))
    out[f'rms_{i}']=dict(reference_check=rel(y,load(f'ffn_norm-{i}')),rounded_input=rel(y,z),
                         rounded_output=rel(y,half(y)),narrow_reduction=rel(z,a*inv*w))
print(json.dumps(out,indent=2,allow_nan=False))
