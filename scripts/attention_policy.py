"""Select a replay precision policy from PC285 only. Reuse no transfer observations."""
import csv
import math
from pathlib import Path
import sys
from statistics import median

CASES=('control','prose','code')
SINGLE=('norm','q','k','v','key_cache','value_cache','scores','output')


def read(path,pcs):
    rows={}
    with path.open() as f:
        for row in csv.DictReader(f):
            k=int(row.get('input_pc',285)),row['last_row'],row['mode']
            v=float(row['nmse'])
            if not 0<v<math.inf or k in rows:
                raise ValueError(row)
            rows[k]=v
    if set(rows)!={(p,c,m) for p in pcs for c in CASES for m in (*SINGLE,'baseline','kv','qkv','full')}:
        raise ValueError('unexpected cases')
    return rows


def policies(train):
    # Budget of one promoted stage in balanced mode. No measured cost model.
    def score(m):
        return max(train[285,c,m]/train[285,c,'baseline'] for c in CASES)
    return {'performance':'baseline','balanced':min(('baseline',*SINGLE),key=score),'accuracy':'full'}


def audit():
    choices=policies(read(Path('results/attention26.csv'),[285]))
    pcs=(10,21,32,296)
    rows=read(Path('results/attention26-transfer.csv'),pcs)
    for label,mode in choices.items():
        for pc in pcs:
            pct=[100*(1-rows[pc,c,mode]/rows[pc,c,'baseline']) for c in CASES]
            yield label,mode,pc,round(min(pct),4),round(median(pct),4),round(max(pct),4)


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('preset mode pc min_reduction_pct median_reduction_pct max_reduction_pct'.split())
    out.writerows(audit())
