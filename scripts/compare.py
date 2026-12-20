"""Compare full vocabulary FP32 logits on identical histories."""
import argparse
import json
import numpy as np


def compare(ref, test):
    if ref.shape != test.shape or not len(ref) or ref.shape[1] < 10:
        raise ValueError("incompatible logits")
    hits = {1: 0, 5: 0, 10: 0}
    kl, cosine, flips, gaps = [], [], [], []
    peak = 0.
    for i, (u, v) in enumerate(zip(ref, test)):
        a, b = u.astype(float), v.astype(float)
        if not np.isfinite([a,b]).all():
            raise ValueError("nonfinite logits")
        peak = max(peak, float(abs(a-b).max()))
        cosine.append(float(a @ b / (np.linalg.norm(a)*np.linalg.norm(b))))
        a -= np.logaddexp.reduce(a)
        b -= np.logaddexp.reduce(b)
        kl.append(float(np.exp(a) @ (a-b)))
        top = np.argpartition(-a,1)[:2]
        gap = float(a[top[0]]-a[top[1]])
        gaps.append(gap)
        if a.argmax() != b.argmax():
            flips.append(dict(position=i, cpu_margin=gap, cpu=int(a.argmax()), test=int(b.argmax())))
        for k in hits:
            hits[k] += int(np.count_nonzero(b > b[a.argmax()]) < k)
    return dict(rows=len(ref), cpu_winner_in_test_top_k=hits, max_absolute_error=peak,
                minimum_cosine=min(cosine), mean_kl_nats=sum(kl)/len(kl), flips=flips,
                cpu_margins_below_0_1=sum(g < .1 for g in gaps))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cpu')
    parser.add_argument('test')
    parser.add_argument('--vocab', type=int, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(*(np.memmap(p, dtype='<f4', mode='r').reshape(-1,args.vocab)
                               for p in (args.cpu,args.test))), indent=2, allow_nan=False))
