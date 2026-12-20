"""Check the affinity control against the paired CPU output."""
import hashlib
import json
from pathlib import Path
import re

ref = json.loads(Path('results/paired-llama.json').read_text())
records = []
for index in 'abc':
    for tag, cpus in [('mixed','0-11'),('performance','6-17')]:
        base = Path('local/affinity')/f'{index}-{tag}'
        run = json.loads(base.with_suffix('.json').read_text())
        log = base.with_suffix('.log').read_text()
        assert run['ids_sha256'] == ref['prompt_sha256'] and run['backend']=='cpu'
        assert run['affinity']==cpus and run['repeat_exact']
        cold,warm = run['runs']
        assert cold['tokens']==warm['tokens']
        assert hashlib.sha256(json.dumps(warm['tokens']).encode()).hexdigest()==ref['samples']['cpu'][0]['response_sha256']
        assert 'offloaded 0/17 layers' in log
        records.append(dict(round=index,cpus=cpus,cold_tg=cold['tg'],warm_tg=warm['tg'],
                            warm_first_ms=warm['first_ms'],ready_ms=run['ready_ms'],
                            start_c=float(re.search(r'sensors, ([\d.]+) C',log)[1]),
                            peak_c=float(re.search(r'Sampled peak ([\d.]+) C',log)[1])))
        assert records[-1]['start_c']<58 and records[-1]['peak_c']<80
print(json.dumps(records,indent=2,allow_nan=False))
