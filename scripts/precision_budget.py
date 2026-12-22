"""Frozen query-only allocation rules using existing replay rows."""
import csv
import math
import sys
from pathlib import Path


def screen(path):
    data={}
    with path.open() as stream:
        for row in csv.DictReader(stream):
            key=int(row['block']),int(row['row'])
            values=tuple(float(row[k+'_nmse']) for k in ('staged','full_weight','full_output'))
            if key in data or not all(math.isfinite(x) and x>=0 for x in values):
                raise ValueError('invalid measurement')
            data[key]=values
    blocks=range(28)
    if set(data)!={(b,i) for b in blocks for i in range(7)}:
        raise ValueError('incomplete grid')
    for mode,col in [('weight',1),('output',2)]:
        gains={b:sum(data[b,i][0]-data[b,i][col] for i in (1,2,3)) for b in blocks}
        order=sorted(blocks,key=lambda b:(-gains[b],b))
        for count in (0,1,4,8,14,28):
            chosen=[b for b in order[:count] if gains[b]>0]
            for i in (4,5,6):
                ref=sum(data[b,i][0] for b in blocks)
                error=sum(data[b,i][col if b in chosen else 0] for b in blocks)
                yield mode,count,' '.join(map(str,chosen)),i,ref,error,round(100*(1-error/ref),3)


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('mode cap selected row baseline_sum_nmse simulated_sum_nmse reduction_pct'.split())
    out.writerows(screen(Path('results/query-layers.csv')))
