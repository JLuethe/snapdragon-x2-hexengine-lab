"""Summarize independent greedy outputs and match listener messages to monotonic traces."""
from collections import Counter
import json
import hashlib
from pathlib import Path
import re
from statistics import median
from diverse import cases
from shutdown import classify

def digest(ids):
    return hashlib.sha256(json.dumps(ids,separators=(',',':')).encode()).hexdigest()

d=Path('local/free-q25')
modes=('hmx','first','two')
out={}
traces={}
labels=Counter()
peaks=[]
for case in [*cases(),'prose','code']:
    samples={}
    for mode in ('cpu',*modes):
        base=d/f'{case}-{mode}'
        assert base.with_suffix('.ok').exists()
        row=json.loads(base.with_suffix('.json').read_text())
        assert row['case']==case and row['mode']==mode
        log=base.with_suffix('.err').read_text()
        peaks.append(float(re.search(r'Sampled peak ([\d.]+)',log)[1]))
        if mode=='cpu':
            ref=row['ids']
            continue
        ids=row['ids']
        prefix=next((i for i,(a,b) in enumerate(zip(ref,ids)) if a!=b),min(len(ids),len(ref)))
        samples[mode]=dict(sha256=digest(ids),length=len(ids),shared_prefix=prefix,exact=ref==ids,
                           prefill_ms=row['prefill_ms'])
        events=sorted((int(t),tag,int(n)) for t,tag,n in
                      re.findall(r'^X2TRACE (\d+) (\w+) (\d+)$',log,re.M))
        assert events[0][1]=='exit_begin' and events[-1][1]=='joined'
        trace=[(t-events[0][0],tag,n) for t,tag,n in events]
        label=classify(base.with_suffix('.journal').read_text())
        labels[label]+=1
        def at(tag):
            values=[t for t,k,v in trace if k==tag]
            assert len(values)==1
            return values[0]
        assert at('exit_return')<=at('deinit')<at('joined')
        if label=='listener_badstate_during_close':
            assert any(t<at('deinit') and k=='response' and v==0x8000040d for t,k,v in trace)
            assert any(k=='listener_exiting_check' and v==0 for t,k,v in trace)
        elif label=='session_not_initialized_during_close':
            assert any(k=='response' and v==0 for t,k,v in trace)
            assert any(max(at('deinit'),at('ref_begin'))<=t<=at('listener_exiting_check')
                       and k=='ref_deinit' and v==107 for t,k,v in trace)
        elif label!='no_error_seen':
            raise ValueError((base,label))
        traces[base.name]=dict(label=label,relative_ns=trace)
    out[case]=dict(cpu_sha256=digest(ref),cpu_length=len(ref),**samples)
summary={}
for mode in modes:
    samples=[r[mode] for r in out.values()]
    summary[mode]=dict(exact=sum(r['exact'] for r in samples),
                       shared_prefix=sum(r['shared_prefix'] for r in samples),
                       median_prefill_ms=median(r['prefill_ms'] for r in samples))
print(json.dumps(dict(peak_c=max(peaks),summary=summary,windows=out,shutdown=labels,traces=traces),
                 indent=2,allow_nan=False))
