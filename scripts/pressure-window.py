"""Compare retained pressure windows across successful and stopped guarded jobs."""
import csv
import json
from pathlib import Path
import sys


def value(text, key):
    fields=text.splitlines()[0].split()
    if fields[0]!='some':
        raise ValueError('missing some pressure')
    return dict(item.split('=') for item in fields[1:])[key]


def report(folder):
    samples=list(map(json.loads,(folder/'pressure.jsonl').read_text().splitlines()))
    events=dict(line.split() for line in (folder/'memory-events').read_text().splitlines())
    if len(samples)<2 or any(a['monotonic_ns']>=b['monotonic_ns'] for a,b in zip(samples,samples[1:])):
        raise ValueError('bad pressure window')
    stats=[int((folder/'exit').read_text()),round(int((folder/'memory-peak').read_text())/2**30,3),
           round(min(s['available_kib'] for s in samples)/2**20,3),int(events['high']),int(events['oom_kill'])]
    for field in ('host','service','parent_1'):
        rows=[s for s in samples if field in s['psi']]
        if len(rows)<2:
            raise ValueError('missing scope')
        duration=rows[-1]['monotonic_ns']-rows[0]['monotonic_ns']
        stalled=[int(value(r['psi'][field],'total')) for r in rows]
        peak=max(float(value(r['psi'][field],'avg10')) for r in rows)
        yield [*stats,field,round(duration/1e9,3),peak,round((stalled[-1]-stalled[0])/1e6,4)]


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('case exit peak_gib min_available_gib high_events oom_kill scope retained_seconds peak_avg10_pct stalled_seconds'.split())
    for spec in sys.argv[1:]:
        label,path=spec.split('=',1)
        out.writerows([label,*row] for row in report(Path(path)))
