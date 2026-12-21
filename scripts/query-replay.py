"""Condition Qwen2.5 query error on each recorded normalization output."""
import csv
from pathlib import Path
import sys
from replay import GGUFReader, np, quant

folder = Path(sys.argv[1])
if (folder/'exit').read_text().strip() != '0':
    raise ValueError('failed session')
log = (folder/'out').read_text()
trace = [line for line in log.splitlines() if line.startswith('trace pc=')]
if trace != [f'trace pc={pc} op={pc+1} M={m} width=1536'
             for pc in (0,1) for m in (1,64)]*3 or log.count('CDSP session rc=0x0')!=1:
    raise ValueError('unexpected operation sequence')
model = GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
def read(i,pc,phase):
    name = f'pc{pc}-{phase}.bin'
    raw = (folder/f'run{i}-{name}').read_bytes()
    if (raw==(folder/f'run0-{name}').read_bytes()) != (i!=1):
        raise ValueError('invalid A/B/A sequence')
    x = np.frombuffer(raw,dtype='<f4')
    if x.shape!=(1536,) or not np.isfinite(x).all():
        raise ValueError('invalid vector')
    return x


def metrics(y,ref):
    delta = y.astype('f8')-ref
    energy = np.sum(ref.astype('f8')**2)
    if not np.isfinite(delta).all() or not energy>0:
        raise ValueError('invalid reference')
    return [delta@delta/energy,abs(delta).max()]


writer = csv.writer(sys.stdout,lineterminator='\n')
writer.writerow('block run phase activation weight_round output_round nmse peak_abs'.split())
half = lambda a: a.astype('f2').astype('f4')
for block in (0,26):
    name = f'blk.{block}.attn_q.weight'
    if model.t[name][1] != 12:
        raise ValueError('expected Q4_K')
    w = model.load_f32(name)
    bias = model.load_f32(f'blk.{block}.attn_q.bias').ravel()
    if w.shape!=(1536,1536) or bias.shape!=(1536,):
        raise ValueError('unexpected projection shape')
    wh = half(w)
    # pf_deq_q4_k rounds scale and minimum separately before deq_apply.
    _, codes, params = model.codes(name)
    codes = codes.reshape(1536,6,8,32).astype('f4')
    scale = params['d'].view('<f2').astype('f4')[:,:,None,None]*params['sc'][...,None]
    minimum = params['dmin'].view('<f2').astype('f4')[:,:,None,None]*params['m'][...,None]
    if not np.array_equal((codes*scale-minimum).reshape(w.shape), w):
        raise ValueError('Q4_K reconstruction mismatch')
    staged = half(codes*half(scale)-half(minimum)).reshape(w.shape)
    separate = half(half(codes*half(scale))-half(minimum)).reshape(w.shape)
    for i,case in enumerate(('control','prose','code')):
        for phase in (0,1):
            if block==0:
                x,y = (read(i,pc,phase) for pc in (0,1))
                label = str(i)
            else:
                directory, = Path('local/trace').glob(case+'-286,*')
                x,y = (np.fromfile(directory/f'pc{pc}-{phase}.bin',dtype='<f4') for pc in (286,287))
                if x.shape!=(1536,) or y.shape!=(1536,) or not np.isfinite(x).all():
                    raise ValueError('invalid block 26 trace')
                label = case
            if phase and not np.array_equal(x,half(x)):
                raise ValueError('HMX input is not binary16')
            for activation,z in [('recorded',x),('signed8_256',quant(x))]:
                for weights,matrix in [('f32',w),('f16',wh),('staged',staged),('separate',separate)]:
                    dot = matrix@z
                    for output,proj in [('f32',dot),('f16',half(dot))]:
                        writer.writerow([block,label,phase,activation,weights,output,*metrics(y,proj+bias)])
