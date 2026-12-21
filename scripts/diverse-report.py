"""Summarize new windows separately from the original control set."""
from pathlib import Path
import re
import json
from diverse import cases

rows={}
for name in cases():
    folder=Path('local/windows/q25')/name
    assert (folder/'verified').is_file()
    d=json.loads((folder/'report.json').read_text())
    assert d['count']==128 and d['window']==name
    r=d['rows']
    assert len(r)==128 and all(i==x['position'] for i,x in enumerate(r))
    peak=max(float(re.search(r'Sampled peak ([\d.]+)',(folder/f).read_text(errors='replace'))[1])
             for f in ['device.log','cpu.log'])
    rows[name]=dict(hash=d['sha256'],peak=peak,ppl=d['ppl'])
    for key in ('cpu_hmx','cpu_gemv','hmx_gemv'):
        summary=d['summary'][key]
        assert summary['flips']==[i for i,x in enumerate(r) if not x[key]['same']]
        rows[name][key]=dict(summary,kl_peak=max(x[key]['kl'] for x in r),
                             kl_after_two=sum(x[key]['kl'] for x in r[2:])/126)
assert len(set(r['hash'] for r in rows.values()))==len(rows)
print(json.dumps(rows,indent=2,allow_nan=False))
