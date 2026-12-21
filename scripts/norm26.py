"""Check the selective block 26 normalization against the actual incoming residual."""
import csv
from pathlib import Path
import sys

from address_budget import read
from replay import GGUFReader, np
from vtcm_report import parse


def rounded(x):
    groups = x.reshape(-1, 256)
    scale = abs(groups).max(axis=1, keepdims=True) / np.float32(127)
    inv = np.divide(np.float32(1), scale, out=np.zeros_like(scale), where=scale > 0)
    q = np.floor(abs(groups * inv) + np.float32(0.5))
    return (np.copysign(q, groups) * scale).ravel()


def compare(folder, prefix, label, phase, selective):
    def vector(pc):
        x = np.fromfile(folder / f'{prefix}pc{pc}-{phase}.bin', dtype='<f4')
        assert x.shape == (1536,) and np.isfinite(x).all()
        return x
    x, observed = vector(291), vector(292)
    ref = x / np.sqrt(np.mean(x*x) + eps) * gain
    target = rounded(ref) if selective and phase else ref
    if phase:
        target = target.astype('f2').astype('f4')
    assert np.isfinite(target).all() and np.linalg.norm(target) > 0
    delta = observed.astype('f8') - target
    return [label, phase, int(selective and phase), np.sum(delta**2)/np.sum(target.astype('f8')**2),
            max(abs(delta)), np.count_nonzero(delta), np.linalg.norm(observed-ref)]


if __name__ == '__main__':
    h, ops = read(Path('local/q25/model.hex2'))
    assert h[3] == 1536 and ops[291][0] == 2 and ops[292][0] == 1
    eps = np.float32(h[10])
    gain = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf').load_f32('blk.26.ffn_norm.weight').ravel()
    assert gain.shape == (1536,)
    rows = []
    if len(sys.argv) == 1:
        for case in ('control','prose','code'):
            path, = Path('local/trace').glob(f'{case}-*/pc292-0.bin')
            for phase in range(2):
                rows.append(compare(path.parent, '', case, phase, False))
    else:
        folder = Path(sys.argv[1])
        assert (folder/'exit').read_text().strip() == '0'
        parse((folder/'out').read_text(), 291)
        for i in range(3):
            for phase in range(2):
                for pc in (291,292):
                    suffix = f'pc{pc}-{phase}.bin'
                    same = (folder/f'run{i}-{suffix}').read_bytes() == (folder/f'run0-{suffix}').read_bytes()
                    assert same == (i != 1)
                rows.append(compare(folder, f'run{i}-', i, phase, True))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('input prefill selective nmse_to_target max_abs changed l2_to_fp32'.split())
    writer.writerows(rows)
