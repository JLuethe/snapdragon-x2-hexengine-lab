"""Trace the same first token across the CPU and two DSP paths."""
from pathlib import Path
import json
import numpy as np

d=Path("local/cpu-rows")
root=Path('local/trace')
ids=(root/'control-0/input.ids').read_text().split()
assert len(ids)==64
rows=[]
for file in sorted(root.glob("control-*/pc*-0.bin")):
    assert (file.parent/'input.ids').read_text().split()==ids
    pc=int(file.name[2:].split('-')[0])
    il,off=divmod(pc,11)
    label={0:'attn_norm',1:'Qcur',2:'Kcur',3:'Vcur',5:'ffn_inp',6:'ffn_norm',10:'l_out'}.get(off)
    cpu=d/f'{label}-{il}'
    if off in (1,2,3): cpu=cpu.with_name(cpu.name+' (reshaped)')
    if not label or not cpu.exists(): continue
    a,b,c=[np.fromfile(p,dtype='<f4').astype(float) for p in (cpu,file,file.with_name(f'pc{pc}-1.bin'))]
    a=a[:len(b)]
    assert a.shape==b.shape==c.shape and np.isfinite([a,b,c]).all()
    def rel(x,y):
        return np.linalg.norm(x-y)/np.linalg.norm(x)
    rows.append(dict(layer=il,stage=label,pc=pc,cpu_gemv=rel(a,b),cpu_hmx=rel(a,c),gemv_hmx=rel(b,c)))
print(json.dumps(sorted(rows,key=lambda r:r['pc']),indent=2,allow_nan=False))
