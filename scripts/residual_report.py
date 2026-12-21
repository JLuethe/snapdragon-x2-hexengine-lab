"""Analyze a completed selective block 26 A/B/A dump. Does not launch the DSP."""
import csv
from pathlib import Path
import sys

from ffn_rounding import GGUFReader, half, image_header, matrices, normalized, np, predict, rounded
from vtcm_report import parse


def capture(folder):
    if (folder/'exit').read_text().strip()!='0':
        raise ValueError('failed host')
    log = (folder/'out').read_text()
    records = parse(log,'residual')
    trace = [s for s in log.splitlines() if s.startswith('trace pc=')]
    expected = [f'trace pc={pc} op={1 if pc==292 else 2} M={64 if pf else 1} width=1536'
                for _,pc,pf,*_ in records]
    if trace!=expected or log.count('CDSP session rc=0x0')!=1:
        raise ValueError('invalid operation history')
    vectors = {}
    for i,pc,pf,*_ in records:
        raw = (folder/f'run{i}-pc{pc}-{pf}.bin').read_bytes()
        x = np.frombuffer(raw,dtype='<f4')
        if x.shape!=(1536,) or not np.isfinite(x).all():
            raise ValueError('invalid vector')
        if i and (raw==vectors[0,pc,pf].tobytes())!=(i==2):
            raise ValueError('unexpected A/B/A vector')
        vectors[i,pc,pf] = x
    return vectors


def analyze(vectors,weights,gain,eps):
    for i in range(3):
        for pf in (0,1):
            residual,x,y = (vectors[i,pc,pf] for pc in (291,292,296))
            z = normalized(residual,gain,eps)
            ref = half(rounded(z)) if pf else z
            if pf and not np.array_equal(x,half(x)):
                raise ValueError('non-half prefill vector')
            expected,scale = predict(weights,x,residual,'tiles_weights' if pf else 'gemv')
            # Compare PC 296 twice to separate PC 292 discrepancies from later ones.
            full,_ = predict(weights,ref,residual,'tiles_weights' if pf else 'gemv')
            delta = x.astype('f8')-ref
            yield [i,pf,np.count_nonzero(delta),abs(delta).max(),scale,
                   np.linalg.norm(y-expected),np.linalg.norm(y-full)]


if __name__=='__main__':
    np.seterr(over='raise',invalid='raise')
    vectors = capture(Path(sys.argv[1]))
    header,ops = image_header(Path('local/q25/model.hex2'))
    if [ops[k][0] for k in (291,292,296)]!=[2,1,2]:
        raise ValueError('unexpected program')
    model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    weights = [matrices(model,role) for role in ('gate','up','down')]
    gain = model.load_f32('blk.26.ffn_norm.weight').ravel()
    rows = list(analyze(vectors,weights,gain,np.float32(header[10])))
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('run prefill norm_changed norm_peak scale l2_given_pc292 l2_from_pc291'.split())
    out.writerows(rows)
