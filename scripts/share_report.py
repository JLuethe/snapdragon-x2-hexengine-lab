"""Aggregate completed FFN share logs without publishing prompts or responses."""
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

root=Path(sys.argv[1])
rows=[json.loads(line) for line in (root/'samples.jsonl').read_text().splitlines()]
if len(rows)!=16 or len(set(r['name'] for r in rows))!=16 or not rows[0]['verify']:
    raise ValueError('incomplete comparison')
groups={}
for row in rows:
    text=(root/(row['name']+'.log')).read_text()
    response=text.split('\n---\n',1)[1].split('=== HexEngine v2 telemetry',1)[0]
    if not response.strip():
        raise ValueError('no generated text')
    row['response_sha256']=hashlib.sha256(response.encode()).hexdigest()
    if not row['verify']:
        groups.setdefault((row['fraction'],row['head']),[]).append(row)
for key,group in groups.items():
    if len(group)!=3:
        raise ValueError('expected three runs')
    print(key,{k:median(x[k] for x in group) for k in ('tps','head_ms','dsp_wait_ms','cpu_wait_ms')
               if group[0][k] is not None},file=sys.stderr)
print('distinct responses',len(set(r['response_sha256'] for r in rows)),file=sys.stderr)
print(json.dumps(rows,indent=2))
