"""Check placement and summarize independent continuations without exporting prompts."""
import argparse
from pathlib import Path
import hashlib
import json
import math
import re
from statistics import median

def prefix(a,b):
    assert len(a)==len(b)
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),len(a))

def summary(rows):
    return {k:dict(min=min(vals),median=median(vals),max=max(vals))
            for k in ['first_ms','ready_ms','tg','rss_kib','peak_c','prefix_cpu','prefix_repeat']
            for vals in [[r[k] for r in rows]]}

def report(model,folder):
    output={}
    hashes=set()
    for index in 'abc':
        sequences={}
        for backend in ['cpu','cpu-q8','htp','hex','hex-full']:
            base=folder/f'{model}-512-64-{index}-{backend}'
            raw=json.loads(base.with_suffix('.json').read_text())
            log=base.with_suffix('.log').read_text()
            assert raw['prompt']==512 and raw['backend']==backend and raw['model']==model
            hashes.add(raw['ids_sha256'])
            if backend.startswith('hex'):
                assert 'CDSP session rc=0x0' in log and 'Q8_0 KV' in log
                assert 'HEX2_CPU_FRAC=0.200' in log
                assert ('Built sketch LM head' in log)==(backend=='hex')
            else:
                dtype='q8_0' if backend=='cpu-q8' else 'f16'
                assert all(f'{side} ({dtype})' in log for side in 'KV')
                expected=17 if model=='llama' else 29
                assert f'offloaded {expected if backend=="htp" else 0}/{expected} layers' in log
                assert 'flash_attn            = enabled' in log
                if backend=='htp':
                    assert 'HTP0 model buffer' in log
            cold,warm=raw['runs']
            seq=warm['tokens']
            assert len(seq)==65 and all(isinstance(x,int) and x>=0 for x in seq)
            assert math.isclose(warm['tg'],64000/warm['decode_ms'])
            assert raw['repeat_exact']==(seq==cold['tokens'])
            sequences[backend]=seq
            row=dict(round=index,ready_ms=raw['ready_ms'],rss_kib=raw['rss_kib'],
                     first_ms=warm['first_ms'],tg=warm['tg'],decode_ms=warm['decode_ms'],
                     cold_first_ms=cold['first_ms'],cold_tg=cold['tg'],
                     response_sha256=hashlib.sha256(json.dumps(seq).encode()).hexdigest(),
                     prefix_cpu=prefix(sequences['cpu'],seq),prefix_repeat=prefix(cold['tokens'],seq),
                     start_c=float(re.search(r'sensors, ([\d.]+) C',log)[1]),
                     peak_c=float(re.search(r'Sampled peak ([\d.]+) C',log)[1]))
            assert row['start_c']<58 and row['peak_c']<80
            if backend=='hex-full':
                row['prefix_sketch']=prefix(sequences['hex'],seq)
            output.setdefault(backend,[]).append(row)
    assert len(hashes)==1
    return dict(model=model,prompt_sha256=hashes.pop(),samples=output,
                summary={k:summary(v) for k,v in output.items()})

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',choices=['llama','q25'])
    parser.add_argument('folder',type=Path,default=Path('local/paired'),nargs='?')
    args=parser.parse_args()
    print(json.dumps(report(args.model,args.folder),indent=2,allow_nan=False))
