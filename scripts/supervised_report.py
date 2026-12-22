"""Verify a completed bounded session. No device calls or private data export."""
from pathlib import Path
import csv
import json
import math
import re
import sys

from shutdown import classify
from vtcm_report import parse


def counters(folder):
    if (folder/'exit').read_text().strip()!='0':
        raise ValueError('incomplete case')
    events=dict(line.split() for line in (folder/'memory-events').read_text().splitlines())
    if not {'high','max','oom','oom_kill'}<=events.keys() or any(map(int,events.values())):
        raise ValueError('memory event')
    samples=[json.loads(line) for line in (folder/'pressure.jsonl').read_text().splitlines()]
    available=min(r['available_kib'] for r in samples)
    scopes=set(samples[0]['psi'])
    if not {'service','host'}<=scopes or any(set(r['psi'])!=scopes for r in samples):
        raise ValueError('missing pressure scope')
    readings=[float(re.search(r'some avg10=([\d.]+)',v)[1]) for r in samples for v in r['psi'].values()]
    log=(folder/'log').read_text()
    start=float(re.search(r'Preflight \d+ sensors, ([\d.]+) C',log)[1])
    peak=float(re.search(r'Sampled peak ([\d.]+) C',log)[1])
    if not (0<start<58 and start<=peak<75 and available>=6*1024**2 and max(readings)<10):
        raise ValueError('safety threshold')
    return start,peak,int((folder/'memory-peak').read_text()),available,max(readings)


def session(root):
    for case in ('clean-release-eighth','disk-release-eighth','disk-retain-eighth'):
        folder=root/case
        values=counters(folder)
        records=[json.loads(line) for line in (folder/'out').read_text().splitlines()]
        if values[2]>=2**31 or [r['layer'] for r in records]!=list(range(-2,37)):
            raise ValueError('invalid memory run')
        yield case,*values,records[-2]['RssFile'],'','',''
    baseline=None
    for mode,prefix in [('baseline',6),('bias',6),('triple',6)]+[('natural',i) for i in range(1,7)]:
        folder=root/f'{mode}-{prefix}'
        text=(folder/'out').read_text()
        if classify((folder/'journal').read_text(),100000)!='no_error_seen' or 'CDSP session rc=0x0' not in text:
            raise ValueError('DSP session or shutdown failure')
        rows=parse(text,pf_slots=3 if mode=='triple' else 2)
        dumps={f.name:f.read_bytes() for f in folder.glob('run*-pc*-*.bin')}
        if len(dumps)!=12 or any(len(v)!=6144 for v in dumps.values()):
            raise ValueError('incomplete dumps')
        if mode=='baseline':
            baseline=dumps
        if mode!='natural' and dumps!=baseline:
            raise ValueError('changed mailbox outputs')
        if mode=='natural' and (folder/'check/exit').read_text().strip()!='0':
            raise ValueError('unverified natural row')
        for row in rows:
            if not row[2]:
                continue
            if row[5]!=6881280-4096*(mode=='bias') or row[6]!=483328:
                raise ValueError('unexpected prefill layout')
        yield folder.name,*counters(folder),'',rows[1][7],rows[1][4]-rows[1][8],len(dumps)


def compare(root):
    from natural_projection import check,GGUFReader
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    for prefix in range(1,7):
        folder=root/f'natural-{prefix}'
        rows=list(check(model,folder,prefix))
        for i in (0,1):
            hvx,hmx=rows[i],rows[i+3]
            vals=(*hvx[3:],*hmx[3:])
            if not all(math.isfinite(x) and x>=0 for x in vals) or not hmx[3]:
                raise ValueError('invalid projection')
            yield prefix,i,*vals,hvx[3]/hmx[3]


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    root=Path(sys.argv[1])
    if sys.argv[2:]==['projection']:
        out.writerow('prefix_blocks input hvx_nmse q8_proxy_nmse hvx_proxy_peak_gap hmx_nmse staged_proxy_nmse hmx_proxy_peak_gap hvx_over_hmx_nmse'.split())
        out.writerows(compare(root))
    else:
        out.writerow('case start_c peak_c service_peak_bytes minimum_available_kib peak_some_avg10_percent end_file_rss_kib prefill_slots headroom_bytes dumps'.split())
        out.writerows(session(root))
