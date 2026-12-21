"""Score logits only at a verified shared history."""
import json
from pathlib import Path
import numpy as np
import sys
d=Path(sys.argv[1])
case=d.name
def read(mode):
    ref='cpu' if mode=='f16' else mode
    ids=json.loads((d/(mode+'.json')).read_text())['ids']
    if mode!='f16':
        assert ids==json.loads(Path(f'local/ranked/{case}-{ref}.json').read_text())['ids']
    x=np.fromfile(d/(mode+'.bin'),dtype='<f4').reshape(-1,151936)
    assert len(ids)<=len(x)<=len(ids)+1 and np.isfinite(x).all()
    assert np.array_equal(x[:len(ids)].argmax(1),ids)
    return x

def compare(a,b):
    def prob(x):
        p=np.exp(x.astype(float)-x.max())
        return p/p.sum()
    p,q=prob(a),prob(b)
    i,j=p.argsort()[-100:][::-1],q.argsort()[-100:][::-1]
    return dict(cpu=int(i[0]),other=int(j[0]),cpu_margin=p[i[0]]-p[i[1]],other_margin=q[j[0]]-q[j[1]],
                top100_overlap=len(set(i)&set(j)),tv=abs(p-q).sum()/2,kl=p@np.log(p/q),
                top100_l1=abs(p[i]-q[i]).sum(),top100=[[int(k),p[k],q[k]] for k in i])
a,b,c=map(read,['cpu','0.2','f16'])
n=min(len(a),len(b))
pos=int(np.flatnonzero(a[:n].argmax(1)!=b[:n].argmax(1))[0])
m=min(len(c),len(a))
kvpos=next((i for i in range(m) if c[i].argmax()!=a[i].argmax()),m)
print(json.dumps(dict(case=case,position=pos,device=compare(a[pos],b[pos]),f16_prefix=kvpos,
                      f16=compare(a[pos],c[pos]) if pos<=kvpos and pos<m else None),allow_nan=False))
