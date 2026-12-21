"""Derive answers from archived questions independently of stored grades."""
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys


def answer(kind,question):
    ns=list(map(int,re.findall(r'\d+',question)))
    if kind=='add':
        a,b=ns
        return str(a+b)
    if kind=='multiply':
        a,b=ns
        return str(a*b)
    if kind=='subtract':
        a,b=ns
        return str(a-b)
    if kind=='min':
        return str(min(json.loads(question[question.index('['):].rstrip('.'))))
    if kind=='lookup':
        return re.fullmatch(r'The cup is (\w+)\. The tray is \w+\. What color is the cup\?',question)[1]
    if kind=='json':
        return str(json.loads(question[question.index('{'):].rstrip('.'))['k'])
    if kind=='span':
        return question.split()[-1]
    if kind=='parity':
        n,=ns
        return ('even','odd')[n%2]
    if kind=='logic':
        threshold,actual=ns
        return 'yes' if actual>threshold else 'no'
    if kind=='units':
        n,=ns
        return str(60*n)
    raise ValueError(kind)


def audit(rows):
    if len(rows)!=100 or len({r['question'] for r in rows})!=100:
        raise ValueError('expected 100 unique questions')
    scores={}
    for i,r in enumerate(rows):
        key=answer(r['kind'],r['question'])
        if key!=r['expected'] or i!=r['index']:
            raise ValueError('key drift')
        cpu,dsp=[r[k].casefold().strip().rstrip('!.') for k in ('cpu_response','response')]
        if (cpu==key,dsp==key)!=(r['cpu_correct'],r['correct']):
            raise ValueError('grade mismatch')
        for name in (r['kind'],'total'):
            s=scores.setdefault(name,Counter())
            s['n']+=1
            s['cpu']+=cpu==key
            s['dsp']+=dsp==key
            s['agree_wrong']+=cpu==dsp and cpu!=key
            s['cpu_only']+=cpu==key and dsp!=key
            s['dsp_only']+=cpu!=key and dsp==key
            s['same']+=cpu==dsp
    return scores


if __name__=='__main__':
    records=json.loads(Path('results/answers.json').read_text())
    scores=audit(records)
    fields='n cpu dsp same agree_wrong cpu_only dsp_only'.split()
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['kind',*fields,'distinct_cpu','distinct_dsp'])
    for kind,s in scores.items():
        subset=[r for r in records if kind=='total' or r['kind']==kind]
        out.writerow([kind,*(s[k] for k in fields),
                      *(len({r[k].casefold() for r in subset}) for k in ('cpu_response','response'))])
