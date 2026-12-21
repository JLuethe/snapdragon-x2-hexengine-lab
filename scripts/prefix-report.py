"""Compare both guarded GEMV prefix experiments against fixed-window controls."""
import json
from pathlib import Path
import re
from statistics import mean
from diverse import cases

base = json.loads(Path('results/diverse.json').read_text())
results = {}
for count, mode in enumerate(('first','two'),1):
    windows = {}
    for name in cases():
        folder = Path('local')/mode/'data/q25'/name
        assert (folder/'verified').exists()
        data = json.loads((folder/'report.json').read_text())
        assert data['sha256']==base[name]['hash'] and data['count']==128
        assert all(row['hmx_gemv']['kl']==0 for row in data['rows'][:count])
        summary = data['summary']['cpu_hmx']
        assert data['summary']['cpu_gemv']['flips']==base[name]['cpu_gemv']['flips']
        peak = float(re.search(r'Sampled peak ([\d.]+)',(folder/'device.log').read_text())[1])
        windows[name] = dict(peak=peak,kl=summary['kl_mean'],flips=summary['flips'],
                             second_kl=data['rows'][1]['cpu_hmx']['kl'])
    results[mode] = dict(windows=windows,mean_kl=mean(r['kl'] for r in windows.values()),
                         flips=sum(len(r['flips']) for r in windows.values()),
                         peak=max(r['peak'] for r in windows.values()))
print(json.dumps(results,indent=2,allow_nan=False))
