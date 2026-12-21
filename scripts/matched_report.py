"""Require the identical Q projection input in both archived first-row dumps."""
import csv
from pathlib import Path
import sys
from replay import GGUFReader, np
from vtcm_report import parse


def lane(i):
    k = np.arange(1536)
    q = np.where(k % 32 == 0, 127, (k * 73 + 19) % 253 - 126)
    x = (-q if i == 1 else q).astype('f4') * np.float32(1 / 128)
    assert np.array_equal(x.astype('f2').astype('f4'), x)
    for width in (32, 256):
        groups = x.reshape(-1, width)
        d = abs(groups).max(axis=1, keepdims=True) / np.float32(127)
        assert np.array_equal(np.rint(groups/d)*d, groups)
    return x


def verify(folder, w, b):
    if (folder/'exit').read_text().strip() != '0':
        raise ValueError("failed host")
    parse((folder/'out').read_text())
    rows = []
    for i in range(3):
        x = lane(i)
        ref = w @ x + b
        assert np.isfinite(ref).all() and np.linalg.norm(ref)>0
        for phase in range(2):
            prefix = folder/f'run{i}-pc0-{phase}.bin'
            if prefix.read_bytes() != x.astype('<f4').tobytes():
                raise ValueError("unequal first projection input")
            name = f'pc1-{phase}.bin'
            data = (folder/f'run{i}-{name}').read_bytes()
            if (data == (folder/f'run0-{name}').read_bytes()) != (i != 1):
                raise ValueError("unexpected A/B/A projection response")
            y = np.frombuffer(data, dtype='<f4')
            if y.shape != ref.shape or not np.isfinite(y).all():
                raise ValueError("invalid projection")
            delta = y.astype('f8')-ref
            rows.append([i, phase, delta@delta / np.sum(ref.astype('f8')**2), max(abs(delta))])
    return rows


if __name__ == '__main__':
    model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    rows = verify(Path(sys.argv[1]), model.load_f32('blk.0.attn_q.weight'),
                  model.load_f32('blk.0.attn_q.bias').ravel())
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow('input prefill nmse_cpu max_abs'.split())
    writer.writerows(rows)
