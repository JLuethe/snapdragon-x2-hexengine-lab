"""Prepare short histories or score three complete vocabulary distributions."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

PROSE = """The orchard stood on a narrow shelf above the river. For years the fruit
had gone to market by boat. But the old bridge was open again and the growers
had hired an early truck. On the morning of the first trip a heavy fog settled
in the valley. The driver stopped at the gate and walked down to the water.
She could hear the bell of a small ferry crossing the channel. She counted
the seconds between each strike and waited for the sound to fade before
walking back up the hill. When she reached the gate, a boy had arrived with
a crate of pears and a folded note. He asked her to take the last three
crates to the village school before the morning rush."""
CODE = '''def intervals(events):
    """Yield the occupied spans of a set of half-open intervals."""
    points = []
    for start, end in events:
        if start > end:
            raise ValueError("negative duration")
        if start != end:
            points.append((start, 1))
            points.append((end, -1))
    depth = 0
    for instant, change in sorted(points):
        if depth == 0:
            first = instant
        depth += change
        if depth == 0:
            yield first, instant

def occupied_time(events):
    return sum(end - start for start, end in intervals(events))

assert occupied_time([(1, 4), (2, 5)]) == 4
'''

def prepare(folder, model):
    sys.path.insert(0, str(Path('local/upstream/tools').resolve()))
    from gguf_to_tokenizer import EdgeTokenizer
    tok = EdgeTokenizer(model.resolve(), cache=folder/'tokenizer')
    from diverse import cases
    ids = tok.encode({'prose': PROSE, 'code': CODE, **cases()}[folder.name])[:128]
    assert len(ids) == 128
    (folder/'input.ids').write_text(' '.join(map(str, ids))+'\n')

def score(folder):
    raw = (folder/'input.ids').read_bytes()
    ids = [int(i) for i in raw.split()]
    names = ['cpu','hmx','gemv']
    vocab = {'q25':151936, 'llama':128256}[folder.parent.name]
    assert len(ids) in (64,128) and min(ids)>=0 and max(ids)<vocab
    arrays = [np.memmap(folder/(name+'.bin'), mode='r', dtype='<f4').reshape(len(ids),vocab)
              for name in names]
    pairs = [(0,1),(0,2),(1,2)]
    rows = []
    for i, scores in enumerate(zip(*arrays)):
        logits = np.array(scores, dtype=np.float64)
        assert np.isfinite(logits).all()
        logits -= logits.max(axis=1,keepdims=True)
        logits -= np.log(np.exp(logits).sum(axis=1,keepdims=True))
        winners = logits.argmax(axis=1)
        row = dict(position=i)
        if i+1<len(ids):
            row['loss'] = dict(zip(names,(-logits[:,ids[i+1]]).tolist()))
        for a,b in pairs:
            row[names[a]+'_'+names[b]] = dict(
                kl=float(np.exp(logits[a]) @ (logits[a]-logits[b])),
                same=bool(winners[a]==winners[b]))
        rows.append(row)
    summary = {}
    for a,b in pairs:
        key = names[a]+'_'+names[b]
        samples = [r[key] for r in rows]
        kl = [s['kl'] for s in samples]
        summary[key] = dict(kl_mean=float(np.mean(kl)),kl_first=kl[0],
                            kl_rest=float(np.mean(kl[1:])),worst=int(np.argmax(kl)),
                            flips=[i for i,s in enumerate(samples) if not s['same']])
    return dict(model=folder.parent.name,window=folder.name,sha256=hashlib.sha256(raw).hexdigest(),
                count=len(ids),summary=summary,rows=rows,
                ppl={n:float(np.exp(np.mean([r['loss'][n] for r in rows[:-1]]))) for n in names})

if __name__ == '__main__':
    folder = Path(sys.argv[1])
    if len(sys.argv)==3:
        prepare(folder, Path(sys.argv[2]))
    else:
        print(json.dumps(score(folder),allow_nan=False))
