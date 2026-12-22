"""Grade only completed private runs against regenerated domain keys."""
import csv
import json
from pathlib import Path
import re
import sys
from domain_cases import cases


def load(root):
    rows=[]
    keys=list(cases())
    for i in range(10):
        folder=root/str(i)
        if not (folder/'verified').is_file():
            raise ValueError(f'unverified batch {i}')
        batch=json.loads((folder/'scored.json').read_text())
        if len(batch)!=10:
            raise ValueError('incomplete batch')
        for row in batch:
            j=len(rows)
            k,q,a=keys[j]
            if (row['index'],row['kind'],row['question'],row['expected'])!=(j,k,q,str(a)):
                raise ValueError('unexpected prompt or answer key')
            value=re.sub(r'[.!]$','',row['response'].strip()).strip()
            if row['correct'] is not (value==str(a)):
                raise ValueError('inconsistent grade')
            rows.append((value,value==str(a)))
    return rows


if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('local')
    cpu,dsp=[load(root/p) for p in ('answers-cpu-domain','answers-domain')]
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('domain n correct_cpu correct_dsp same shared_errors'.split())
    for label,start in [('math',0),('python_output',5)]:
        ids=[i for i in range(100) if start<=i%10<start+5]
        out.writerow([label,len(ids),sum(cpu[i][1] for i in ids),sum(dsp[i][1] for i in ids),
                      sum(cpu[i][0]==dsp[i][0] for i in ids),
                      sum(cpu[i]==dsp[i] and not cpu[i][1] for i in ids)])
