"""Screen candidate execution presets using saved teacher-forced logits."""
import csv
import sys
from pathlib import Path

import numpy as np

out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('case preset positions different_winners first_kl mean_kl reference_first predicted_first'.split())
for name in ('control','prose','code','math','json','arabic','chinese','sql','dialogue','markdown','poem'):
    root=Path('local/windows/q25')/name
    ids=(root/'input.ids').read_text().split()
    def load(folder,file):
        assert (folder/'verified').exists()
        assert (folder/'input.ids').read_text().split()==ids
        scores=np.memmap(folder/(file+'.bin'),dtype='<f4',mode='r').reshape(len(ids),151936)
        assert np.isfinite(scores).all()
        return scores
    cpu=load(root,'cpu')
    modes=[('performance',root,'hmx'),('balanced',Path('local/first/data/q25')/name,'hmx'),
           ('accuracy',root,'gemv')]
    if name in ('control','prose','code'):
        modes.append(('block26',Path('local/layer26/q25')/name,'hmx'))
    for label,d,key in modes:
        test=load(d,key)
        losses=[]
        def log_prob(row):
            x=row.astype('f8')
            x-=x.max()
            return x-np.log(np.exp(x).sum())
        for a,b in zip(cpu,test):
            p=log_prob(a)
            losses.append(np.exp(p)@(p-log_prob(b)))
        out.writerow([name,label,len(ids),int((cpu.argmax(1)!=test.argmax(1)).sum()),
                      losses[0],np.mean(losses),cpu[0].argmax(),test[0].argmax()])
