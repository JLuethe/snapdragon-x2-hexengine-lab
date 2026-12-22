import csv
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('case layer rss_kib service_bytes file_bytes anon_bytes service_psi_us host_compact_stalls'.split())
for name in (('disk-retain','disk-release','clean-release') if len(sys.argv)>2 else ('mapped-retain','mapped-release')):
    d=root/name
    rows=list(map(json.loads,(d/'out').read_text().splitlines()))
    if (d/'exit').read_text().strip()!='0' or [r['layer'] for r in rows]!=list(range(-2,37)):
        raise ValueError('incomplete run')
    if (d/'log').read_text().count('repack tensor')!=253 or int((d/'memory-peak').read_text())>=512<<20:
        raise ValueError('invalid trace')
    for a,b in zip(rows,rows[1:]):
        out.writerow([name,b['layer'],b['VmRSS'],b['current'],b['file_bytes'],b['anon_bytes'],
                      b['psi_us']['service']-a['psi_us']['service'],b['compact_stall']-a['compact_stall']])
