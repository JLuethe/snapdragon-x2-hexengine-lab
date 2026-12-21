"""Audit three consecutive inputs on one Qwen2.5 CDSP session."""
from address_budget import read,align
from replay import GGUFReader,np
from shutdown import classify
from pathlib import Path
import csv
import sys

d=Path(sys.argv[1])
assert (d/'exit').read_text().strip()=='0'
log=(d/'out').read_text()
assert log.count('CDSP session rc=0x0')==1 and log.count('trace pc=')==12
print(classify((d/'journal').read_text()),file=sys.stderr)
image=Path('local/q25/model.hex2')
h,ops=read(image)
assert (h[3],h[4],h[5],h[6],h[7])==(1536,8960,12,2,128)
emb=np.memmap(image,dtype='<f2',mode='r',offset=h[18]+h[24],shape=(h[8],h[3]))
model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
gain=model.load_f32('blk.0.attn_norm.weight').ravel()
w=model.load_f32('blk.0.attn_q.weight')
bias=model.load_f32('blk.0.attn_q.bias').ravel()
tokens=list(map(int,Path('local/trace/control-0/input.ids').read_text().split()))
writer=csv.writer(sys.stdout,lineterminator='\n')
writer.writerow('input pc phase nmse_cpu peak_abs identical_to_first'.split())
for i,token in enumerate([tokens[0],tokens[1],tokens[0]]):
    x=emb[token].astype('f4')
    z=x/np.sqrt(np.mean(x*x)+np.float32(h[10]))*gain
    for pc,ref in enumerate([z,w@z+bias]):
        for phase in range(2):
            path=f'pc{pc}-{phase}.bin'
            y=np.fromfile(d/f'run{i}-{path}',dtype='<f4')
            assert y.shape==ref.shape and np.isfinite(y).all()
            same=(d/f'run0-{path}').read_bytes()==(d/f'run{i}-{path}').read_bytes()
            assert same==(i!=1)
            delta=y.astype('f8')-ref
            writer.writerow([i,pc,phase,delta@delta/(ref@ref),max(abs(delta)),int(same)])
# Layout estimates for the pinned program at the reported capacities, not dynamic counters.
assert 'VTCM 8.00 MiB' in log and 'ring 4 x 832 KiB' in log and '2 x 1664 KiB' in log
base=align(h[15],4096)+4096
grant=8<<20
decode=base+sum(align(16*k*4,4096) for k in (1536,8960,8960,8960,256,1536))
decode+=4096+2*(4096*256+4096*16)
slot=(grant-decode)//(4*4096)*4096
assert slot>>16==13
pre=base+64*1536*4+2*64*8960*2+64*1536*2+4096
e=1664*1024
s=align(max(min(e//(64*op[5]),op[4]//32)*op[7] for op in ops if op[0]==2),4096)
assert pre+2*e+2*s<=grant
print('layout bytes',base,decode,slot,decode+4*slot,pre,e,s,pre+2*e+2*s,file=sys.stderr)
for candidate in range((grant-pre)//131072*65536,e-1,-65536):
    ring=align(max(min(candidate//(64*op[5]),op[4]//32)*op[7] for op in ops if op[0]==2),4096)
    if pre+2*candidate+2*ring+(4096 if candidate&(candidate-1)==0 else 0)<=grant:
        print("highest feasible",candidate,ring,file=sys.stderr)
        assert candidate==e
        break
