"""Reduce successful scaled service telemetry to per-layer deltas."""
import csv
import json
from pathlib import Path
import sys
from repack_plan import budget

root=Path(sys.argv[1])
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('case layer service_peak_bytes packed_bytes rss_kib host_free_2m_units host_free_pages host_compact_stalls host_thp_fallback service_psi_us host_psi_us parent1_psi_us parent2_psi_us'.split())
for name in ('anon-release','anon-retain','file-release','file-retain'):
    d=root/name
    rows=list(map(json.loads,(d/'out').read_text().splitlines()))
    peak=int((d/'memory-peak').read_text())
    if (d/'exit').read_text().strip()!='0' or [r['layer'] for r in rows]!=list(range(-2,37)):
        raise ValueError('failed or incomplete series')
    if (d/'log').read_text().count('repack tensor')!=253 or peak>=512<<20:
        raise ValueError('unexpected repack count or footprint')
    sizes={i:n for i,*_,n in budget()}
    for a,b in zip(rows,rows[1:]):
        if b['time_ns']<=a['time_ns']:
            raise ValueError('invalid order')
        out.writerow([name,b['layer'],peak,sizes.get(b['layer'],0),b['VmRSS'],b['huge_capacity'],b['free_pages'],
                      b['compact_stall']-a['compact_stall'],b['thp_fault_fallback']-a['thp_fault_fallback'],
                      *(b['psi_us'][k]-a['psi_us'][k] for k in ('service','host','parent_1','parent_2'))])
