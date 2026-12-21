"""Re-score archived short answers by task without conflating agreement with correctness."""
from collections import defaultdict
from pathlib import Path
import json
records=json.loads(Path('results/answers.json').read_text())
assert len(records)==len({r['question'] for r in records})==100
groups=defaultdict(list)
for row in records:
    groups[row['kind']].append(row)
groups['total']=records
print('kind,n,cpu_correct,dsp_correct,both_correct,both_wrong,cpu_only,dsp_only,same_text')
for kind,rows in groups.items():
    table={(a,b):0 for a in (True,False) for b in (True,False)}
    for row in rows:
        table[row['cpu_correct'],row['correct']]+=1
    a,b,c,d=table.values()
    print(kind,len(rows),a+b,a+c,a,d,b,c,sum(r['response']==r['cpu_response'] for r in rows),sep=',')
