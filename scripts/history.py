"""Score fixed CPU and HexEngine histories, never crossing a document boundary."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import numpy as np

def score(folder):
    raw=(folder/'64.ids').read_bytes()
    ids=np.fromstring(raw.decode(),dtype=int,sep=' ')
    if len(ids)!=64:
        raise ValueError('expected 64 tokens')
    cpu,hexagon=[np.memmap(folder/file,dtype='<f4',mode='r').reshape(64,-1)
                 for file in ('cpu.bin','hex.bin')]
    if cpu.shape!=hexagon.shape or ids.min()<0 or ids.max()>=cpu.shape[1]:
        raise ValueError('vocabulary mismatch')
    rows=[]
    for i,(a,b) in enumerate(zip(cpu,hexagon)):
        if not np.isfinite(a).all() or not np.isfinite(b).all():
            raise ValueError('nonfinite logits')
        def normalize(x):
            x=x.astype(float)-x.max()
            return x-np.log(np.exp(x).sum())
        a,b=normalize(a),normalize(b)
        item=dict(index=i,kl=float(np.exp(a)@(a-b)),same=bool(a.argmax()==b.argmax()))
        if i+1<len(ids):
            item.update(cpu_nll=float(-a[ids[i+1]]),hex_nll=float(-b[ids[i+1]]))
        rows.append(item)
    summary={}
    for start in (0,1,16,32,48):
        span=rows[start:]
        stats=dict(rows=len(span),scored=len(span)-1,agreement=sum(r['same'] for r in span),
                   mean_kl=sum(r['kl'] for r in span)/len(span))
        for name in ('cpu','hex'):
            stats[name+'_ppl']=math.exp(sum(r[name+'_nll'] for r in span[:-1])/(len(span)-1))
        summary[start]=stats
    return dict(ids_sha256=hashlib.sha256(raw).hexdigest(),suffixes=summary,positions=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    print(json.dumps(score(p.parse_args().folder),indent=2,allow_nan=False))
