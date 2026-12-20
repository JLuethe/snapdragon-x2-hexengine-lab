"""Small CPU controls for scoring and rounding experiments. No DSP execution."""
import json
import math
import numpy as np


def score(probabilities, ids, mask):
    if len(ids)!=len(mask) or len(probabilities)!=len(ids)-1:
        raise ValueError("unaligned labels")
    loss = [-math.log(row[y]) for row,y,keep in zip(probabilities,ids[1:],mask[1:]) if keep]
    if not loss:
        raise ValueError("empty scoring window")
    return math.fsum(loss),len(loss)


def perplexity(parts):
    return math.exp(math.fsum(total for total,_ in parts)/sum(n for _,n in parts))


def scoring():
    a=score([[.25,.75],[.5,.5],[.125,.875]],[1,0,1,0],[False,True,True,False])
    b=score([[.125,.875]],[1,0],[True,True])
    assert a[1]==2 and math.isclose(perplexity([a]),math.sqrt(8))
    assert math.isclose(perplexity([a,b]),4)
    try:
        score([[.25,.75]],[1,0],[False,False])
    except ValueError:
        return dict(single=perplexity([a]),combined=perplexity([a,b]),empty_rejected=True)
    raise AssertionError("masked window accepted")


def replay():
    def trace(delta):
        x=np.arange(8,dtype=np.float32)
        for i in range(6):
            x=x*.5+1
            if i==3:
                x[5]+=delta
            yield x.copy()
    pairs=list(zip(trace(0),trace(.125)))
    diffs=[(i,np.flatnonzero(a!=b).tolist()) for i,(a,b) in enumerate(pairs) if np.any(a!=b)]
    assert diffs[0]==(3,[5])
    return diffs


def rounding():
    rng=np.random.default_rng(42)
    x=(rng.normal(size=4096)*rng.lognormal(0,2,4096)).astype('f2')
    ref=math.fsum(x)
    z=x.astype('f4')
    while z.size>1:
        z=z[::2]+z[1::2]
    lanes=np.zeros(8,dtype='f4')
    for v in x.reshape(-1,8):
        lanes+=v
    sums=dict(serial=np.cumsum(x,dtype='f4')[-1],pairwise=z[0],lanes=lanes.sum())
    return {k:abs(float(v)-ref) for k,v in sums.items()}


def norm():
    rows=[]
    for eps in (1e-5,1e-6,1e-8):
        x=np.array([0,1e-8,-1e-7,1e-6])
        calc=lambda a:a/np.sqrt(np.mean(a*a)+eps)
        ref=calc(x)
        test=calc(x.astype('f2').astype('f4'))
        diff=abs(test-ref)
        rows.append(dict(epsilon=eps,max_abs=float(diff.max()),max_rel_nonzero=float((diff[1:]/abs(ref[1:])).max())))
    return rows


def rope():
    rows={}
    for k in (2048,4096,8192,16384):
        for pos in (k-1,k,k+1):
            angles=pos*500000.**(-np.arange(0,64,2)/64)
            rows[pos]=float(np.max(abs(np.exp(1j*angles)-np.exp(1j*angles.astype('f4')))))
    return rows


def tiled_softmax():
    a=np.array([[1e4,1e4-1,-1e4,-1e4],[0,1,-2,3]],dtype='f4')
    a[1,:2]=-np.inf
    maximum=np.full(len(a),-np.inf,dtype='f4')
    denom=np.zeros(len(a),dtype='f4')
    for tile in np.split(a,2,axis=1):
        for i,row in enumerate(tile):
            if np.isneginf(row).all():
                continue
            m=max(maximum[i],row.max())
            denom[i]=denom[i]*np.exp(maximum[i]-m)+np.exp(row-m).sum()
            maximum[i]=m
    out=np.exp(a-maximum[:,None])/denom[:,None]
    assert np.isfinite(out).all() and np.allclose(out.sum(1),1) and not out[1,:2].any()
    return out.tolist()


if __name__=='__main__':
    print(json.dumps(dict(scoring=scoring(),replay=replay(),sum_abs_error=rounding(),
                          rms=norm(),rope_abs_error=rope(),softmax=tiled_softmax()),indent=2,allow_nan=False))
