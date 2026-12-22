"""Aggregate stall deltas without exporting sibling identifiers."""
import csv
import json
from pathlib import Path
import sys
from supervised_report import counters


def report(folder):
    _, peak, memory, _, psi = counters(folder)
    rows = [json.loads(line) for line in (folder/'out').read_text().splitlines()]
    split = len(rows) == 40
    expected = [-2,-3] + list(range(-1,37)) if split else list(range(-2,37))
    if memory >= 2**31 or [r['layer'] for r in rows] != expected:
        raise ValueError('invalid replay')
    if (folder/'log').read_text().count('repack tensor') != 253:
        raise ValueError('incomplete repack')
    setup = ([('setup',rows[0],rows[1]),('output',rows[1],rows[2])] if split else
             [('setup_output',rows[0],rows[1])])
    for name, a, b in setup + [('layers', rows[-38], rows[-2]),
                       ('readback', rows[-2], rows[-1])]:
        x, y = a['siblings'], b['siblings']
        stable = x.keys() & y.keys()
        deltas = [y[k]-x[k] for k in stable]
        values = [b['psi_us'][k]-a['psi_us'][k] for k in ('host','service','parent_1','parent_2')]
        values += [b[k]-a[k] for k in ('major_faults','direct_scan','refault_file','compact_stall','thp_fault_alloc','thp_fault_fallback')]
        if min(values + deltas) < 0:
            raise ValueError('regressing counter')
        yield (folder.name, name, peak, memory, psi, *values, len(stable),
               len(x.keys() ^ y.keys()), max(deltas, default=0))


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(('case phase peak_c peak_bytes peak_some_avg10 host_us service_us parent1_us parent2_us '
                  'major_faults direct_scan refault_file compact_stall thp_alloc thp_fallback stable_peers '
                  'changed_peers max_peer_us').split())
    for arg in sys.argv[1:]:
        out.writerows(report(Path(arg)))
