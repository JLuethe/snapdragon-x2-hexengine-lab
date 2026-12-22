"""Offline precision selection for the measured Qwen2.5 query projections."""
import csv
import math
from pathlib import Path
from statistics import median
import sys


def plan(rows, budget):
    if not 0 <= budget <= 28:
        raise ValueError('invalid HMX layer budget')
    # Only input 0 informs the selection. Prefer HVX on ties.
    train = {}
    for row in rows:
        if int(row['input']) != 0:
            raise ValueError('calibration only')
        block = int(row['block'])
        errors = [float(row[k]) for k in ('hvx','hmx')]
        if block in train or not all(math.isfinite(x) and x >= 0 for x in errors):
            raise ValueError('invalid calibration')
        train[block] = errors[0]-errors[1]
    if set(train) != set(range(28)):
        raise ValueError('incomplete calibration')
    ranked = sorted(train, key=lambda i: (-train[i], i))
    return [i for i in ranked[:budget] if train[i] > 0]


def evaluate(rows):
    train = [r for r in rows if r['input']=='0']
    test = [r for r in rows if r['input']=='1']
    if len(rows)!=56 or sorted(int(r['block']) for r in test)!=list(range(28)):
        raise ValueError('incomplete evaluation')
    for budget in (0, 4, 8, 14, 21, 28):
        selected = plan(train, budget)
        values = [float(r['hmx' if int(r['block']) in selected else 'hvx']) for r in test]
        if not all(math.isfinite(x) and x >= 0 for x in values):
            raise ValueError('invalid evaluation')
        yield budget, ' '.join(map(str,selected)), sum(values)/28, max(values)


def ring(rows):
    if len(rows)!=96:
        raise ValueError('incomplete trials')
    for i in range(4):
        pair = []
        for prefix in 'ab':
            group = [r for r in rows if r['session']==prefix+str(i) and r['prefill']=='1']
            if len(group)!=6 or any(int(r['slots'])!=(2 if prefix=='a' else 3) for r in group):
                raise ValueError('invalid pair')
            # One endpoint per session, fixed PC and all three inputs.
            times = [float(r['ms']) for r in group if r['pc']=='45']
            if len(times)!=3 or not all(math.isfinite(t) and t>0 for t in times):
                raise ValueError('invalid timer')
            pair.append(median(times))
        yield i, *pair, 100*(pair[1]/pair[0]-1)


if __name__ == '__main__':
    mode = sys.argv[1]
    path, header, fn = {
        'policy': ('live-layers', 'budget hmx_blocks heldout_mean_nmse heldout_max_nmse', evaluate),
        'timing': ('live-ring-timing', 'pair two_ms three_ms change_pct', ring),
    }[mode]
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(header.split())
    with Path(f'results/{path}.csv').open() as f:
        out.writerows(fn(list(csv.DictReader(f))))
