"""Factor activation quantization and accumulator rounding in the archived block-26 replay."""
import csv,sys,ctypes as c
from pathlib import Path
from replay import GGUFReader,quant,np,norm

lib=c.CDLL(str(Path('local/accumulation.so').resolve()))
vec=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
lib.matvec.argtypes=[c.c_size_t,c.c_size_t,vec,vec,vec,c.c_int]
lib.matvec.restype=None

def mv(w,x,low):
    m,n=w.shape
    assert n%32==0 and x.shape==(n,)
    out=np.empty(m,np.float32)
    lib.matvec(m,n,w,np.ascontiguousarray(x,dtype=np.float32),out,int(low))
    assert np.isfinite(out).all()
    return out

def run():
    model=GGUFReader('local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf')
    gate,up,down=[np.ascontiguousarray(model.load_f32('blk.26.ffn_'+name+'.weight'),dtype=np.float32)
                  for name in ('gate','up','down')]
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('case path quantized low_gate_up low_down vs_fp32 vs_same_quant_fp32 vs_observed'.split())
    for case in ('control','prose','code'):
        for i in (0,1):
            def read(pc):
                p,=Path('local/trace').glob(f'{case}-*/pc{pc}-{i}.bin')
                return np.fromfile(p,dtype='<f4')
            residual,x,actual=map(read,(291,292,296))
            assert residual.shape==actual.shape==(down.shape[0],)
            for q in (0,1):
                a=quant(x) if q else x
                for low in (0,1):
                    g=mv(gate,a,low)
                    u=mv(up,a,low)
                    if not low:np.testing.assert_allclose(g,gate@a,rtol=.001,atol=.001)
                    h=(g/(1+np.exp(np.clip(-g,-80,80))))*u
                    if q:h=quant(h)
                    for lo in (0,1):
                        out=residual+mv(down,h,lo)
                        if not low and not lo:
                            base=out
                            if not q:full=out
                        writer.writerow([case,('gemv','hmx')[i],q,low,lo,
                            *[float(norm(out-y)) for y in (full,base,actual)]])
if __name__=='__main__':run()
