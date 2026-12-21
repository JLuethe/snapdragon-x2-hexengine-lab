"""Session-level CPU split chosen from completed rounds only."""
import json
from pathlib import Path
from statistics import median

data={r['label']:r for r in json.loads(Path('results/stream.json').read_text())}
def metrics(mode,rounds):
    runs=[data[r+'-'+mode] for r in rounds]
    samples=[s for a in runs for s in a['samples']]
    return dict(median_rate=median(a['median'] for a in runs),
                wait_ms=median(s['dsp_wait_ms'] for s in samples),
                dma_ms=median(s['decode_dma_ms'] for s in samples))
modes=['mixed','small','large']
train={m:metrics(m,'ab') for m in modes}
winner=max(modes,key=lambda m:train[m]['median_rate'])
test={m:metrics(m,'c') for m in modes}
print(json.dumps(dict(train=train,selected=winner,test=test,
                      change_pct=100*(test[winner]['median_rate']/test['mixed']['median_rate']-1)),indent=2))
