"""Report each completed replay individually, with setup and verification separate."""
import csv
import json
from pathlib import Path
import sys

out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('case peak_bytes end_service_bytes end_file_bytes setup_and_output_psi_us repack_psi_us reread_psi_us compact_stalls thp_fallback'.split())
for path in sys.argv[1:]:
    d=Path(path)
    rows=list(map(json.loads,(d/'out').read_text().splitlines()))
    peak=int((d/'memory-peak').read_text())
    if (d/'exit').read_text().strip()!='0' or [r['layer'] for r in rows]!=list(range(-2,37)):
        raise ValueError('incomplete probe')
    cap=(2<<30) if d.name.endswith(('-eighth','-quarter')) else (512<<20)
    if peak>=cap or (d/'log').read_text().count('repack tensor')!=253:
        raise ValueError('unexpected execution')
    psi=[r['psi_us']['service'] for r in rows]
    if min(b-a for a,b in zip(psi,psi[1:]))<0:
        raise ValueError('counter regression')
    out.writerow([d.name,peak,rows[-2]['current'],rows[-2]['file_bytes'],
                  psi[1]-psi[0],psi[-2]-psi[1],psi[-1]-psi[-2],
                  *(rows[-1][k]-rows[0][k] for k in ('compact_stall','thp_fault_fallback'))])
