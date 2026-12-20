"""Join paired accuracy and throughput evidence without scores or token IDs."""
import json
from pathlib import Path
import re
from statistics import median

def summarize():
    variants = {}
    for name, base in [('llama', 'windows/llama'), ('q25','windows/q25'), ('split','first/data/q25'), ('round','layer26/q25')]:
        cases = {}
        for case in ('control','prose','code'):
            path = Path('local')/base/case
            assert (path/'verified').exists()
            data = json.loads((path/'report.json').read_text())
            log = (path/'device.log').read_text()
            data['peak'] = float(re.search(r'Sampled peak ([\d.]+)',log)[1])
            data.pop('rows')
            if name in ('split','round'):
                ref = variants['q25'][case]
                assert ref['sha256']==data['sha256']
                assert ref['summary']['cpu_gemv']==data['summary']['cpu_gemv']
                if name=='split':
                    assert data['summary']['hmx_gemv']['kl_first']==0
            cases[case]=data
        variants[name]=cases
    return dict(accuracy=variants,timing={variant:timing(variant) for variant in ('first','layer26')})

def timing(variant):
    timings={}
    tokens=set()
    for mode in (0,1):
        samples=[]
        for order in 'abc':
            log=Path(f'local/{variant}/timing/{order}{mode}.log').read_text()
            rows=re.findall(r'rep [123]: ([\d.]+) ms -> ([\d.]+) tok/s \((\d+) steps, next token (\d+)\)',log)
            assert len(rows)==3 and all(int(r[2])==8+(mode if variant=="first" else 0) for r in rows)
            tokens.update(r[3] for r in rows)
            samples.append(dict(order=order,peak=float(re.search(r'Sampled peak ([\d.]+)',log)[1]),
                                ms=[float(r[0]) for r in rows],tps=[float(r[1]) for r in rows]))
        timings[mode]=dict(samples=samples,median_tps=median(x for s in samples for x in s['tps']),
                           median_ms=median(x for s in samples for x in s['ms']))
    assert len(tokens)==1
    return timings

if __name__=='__main__':
    print(json.dumps(summarize(),allow_nan=False,indent=2))
