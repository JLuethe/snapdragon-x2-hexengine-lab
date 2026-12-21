"""Test whether small perturbations before the FP16 store explain HMX residuals."""
import csv
from pathlib import Path
import sys
from matched_precision import variants, half
from matched_report import lane, verify
from replay import np, GGUFReader


def sweep(folder, model):
    bias = model.load_f32('blk.0.attn_q.bias').ravel()
    verify(folder, model.load_f32('blk.0.attn_q.weight'), bias)
    w = next(w for name,w in variants(model) if name == 'separate16')
    for i in range(2):
        live = np.fromfile(folder/f'run{i}-pc1-1.bin', dtype='<f4')
        for flush in (False, True):
            weights = np.where(abs(w) < 2**-14, 0, w) if flush else w
            dot = np.sum(weights.astype('f8') * lane(i), axis=1)
            h = dot.astype('f2')
            base = h.astype('f4') + bias
            diff = base != live
            direction = np.where(live > base, np.inf, -np.inf).astype('f2')
            neighbor = np.nextafter(h, direction).astype('f4')
            step = neighbor.astype('f8') - h.astype('f8')
            margin = abs((dot - h.astype('f8')) / step - .5)
            adj = diff & (neighbor + bias == live)
            yield [i, int(flush), int(diff.sum()), int(adj.sum()),
                   *(int((adj & (margin <= t)).sum()) for t in (.01, .05, .1, .25)),
                   float(abs(base-live).max())]


if __name__ == '__main__':
    model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow('input flush mismatches adjacent within_01ulp within_05ulp within_10ulp within_25ulp peak'.split())
    out.writerows(sweep(Path(sys.argv[1]), model))
