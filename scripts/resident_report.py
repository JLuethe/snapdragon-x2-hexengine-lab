"""Aggregate private resident-repack checkpoints without publishing model data."""
import csv
import json
from pathlib import Path
import re
import sys

from supervised_report import counters


def sequence(verified):
    steps = [('ready',-2), ('arena',-2)]
    steps += [(phase,layer) for layer in range(-1,36) for phase in ('source','pack')]
    if verified:
        steps.append(('verify',35))
    return steps + [('release',36)]


def summarize(path, verified):
    start, peak, memory, available, psi = counters(path)
    records = list(map(json.loads,(path/'out').read_text().splitlines()))
    log = (path/'log').read_text()
    if memory >= 2**31 or log.count('repack tensor') != 253:
        raise ValueError('budget or dispatch count')
    has_digest = any(r['phase']=='verify' for r in records)
    if verified and not has_digest:
        raise ValueError('verification required')
    if [(r['phase'],r['layer']) for r in records] != sequence(has_digest):
        raise ValueError('incomplete replay')
    hashes = re.findall(r'^packed_sha256 ([0-9a-f]{64})$',log,re.M)
    if len(hashes) != int(has_digest):
        raise ValueError('missing or unexpected digest')
    durations = dict(source=0,pack=0)
    events = []
    for a,b in zip(records, records[1:]):
        elapsed = b['time_ns']-a['time_ns']
        if elapsed <= 0:
            raise ValueError('invalid clock')
        if b['phase'] in durations:
            durations[b['phase']] += elapsed
        stall = b['psi_us']['service']-a['psi_us']['service']
        diff = [b[k]-a[k] for k in ('compact_stall','compact_fail','major_faults','physical',
                                    'io_us','direct_scan','service_thp')]
        if min([stall]+diff) < 0:
            raise ValueError('counter regression')
        if stall or any(diff[:-1]):
            events.append((b['phase'], b['layer'], round(elapsed/1e6,3), a['huge_capacity'],
                           b['huge_capacity'], stall, *diff))
    first, last = records[0], records[-1]
    summary = (start,peak,memory,available,psi,first['huge_capacity'],
               min(r['huge_capacity'] for r in records),
               *[round(v/1e6,3) for v in durations.values()],
               last['psi_us']['service']-first['psi_us']['service'],
               *[last[k]-first[k] for k in ('compact_stall','compact_fail','major_faults',
                                           'physical','io_us','direct_scan','service_thp')])
    return summary, events, hashes


def report(quarter, resident):
    cases = [(quarter, '8-default'),(quarter, '4-base'),(quarter,'4-default'),
             (resident,'3of8-base'),(resident,'3of8-default')]
    for name,order in [('targeted',('arena','default')),('reverse',('default','arena'))]:
        cases.extend((resident/name,'3of8-'+mode) for mode in order)
    summaries, details, digests = [], [], []
    for i,(root,case) in enumerate(cases,1):
        summary, events, hashes = summarize(root/('resident-'+case), i>5)
        summaries.append((i,case,*summary,int(bool(hashes))))
        details.extend((i,case,*event) for event in events)
        if i>5:
            digests.extend(hashes)
    if len(digests)!=4 or len(set(digests))!=1:
        raise ValueError('packed bytes differ')
    return summaries,details


if __name__ == '__main__':
    summaries, details = report(Path(sys.argv[1]),Path(sys.argv[2]))
    out = csv.writer(sys.stdout,lineterminator='\n')
    if sys.argv[3:]==['events']:
        out.writerow(('trial case phase layer elapsed_ms initial_free_2m final_free_2m service_us '
                      'host_compactions host_failed major_faults physical_bytes io_us direct_scan service_thp').split())
        out.writerows(details)
    else:
        out.writerow(('trial case start_c peak_c peak_bytes min_available_kib max_psi initial_free_2m '
                      'min_free_2m source_ms pack_ms service_us host_compactions host_failed major_faults '
                      'physical_bytes io_us direct_scan service_thp digest_checked').split())
        out.writerows(summaries)
