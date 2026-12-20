"""Read only the header and manifest. Mirror 9ce915e host placement for dense models."""
import json
from pathlib import Path
from struct import Struct

MIB=1<<20
LIMIT=3840*MIB
HEADER=Struct('<10I2f8Q4IQIiiiI3I')
INST=Struct('<4H2IQ4I')

def align(x,n):
    return (x+n-1)//n*n

def read(path):
    with path.open('rb') as f:
        h=HEADER.unpack(f.read(HEADER.size))
        if h[:2]!=(0x32584548,3) or h[20]!=11*h[2]+2 or h[13]!=h[20]*INST.size:
            raise ValueError('unexpected image')
        if h[12]!=4096 or h[18]+h[19]!=path.stat().st_size or h[2]>128:
            raise ValueError('image bounds')
        f.seek(h[12])
        ops=[INST.unpack(f.read(INST.size)) for _ in range(h[20])]
        if [r[0] for r in ops]!=[1,2,2,2,3,2,1,2,2,4,2]*h[2]+[1,0]:
            raise ValueError('unexpected model program')
        return h,ops

def estimate(model,ctx,percent=20,force_full=None):
    h,ops=model
    layers,dim,ffn=h[2:5]
    if not 0<=percent<=100 or ctx<128 or ctx%32 or ctx>49152:
        raise ValueError('range')
    cpu=min(ffn-256,((percent*ffn+12800)//25600)*256)
    kv_width=h[6]*h[7]
    kv=layers*2*(align(ctx*kv_width,4096)+align(ctx*(kv_width//16),4096))
    full=bool(cpu and (h[17]+kv+9*MIB<=3072*MIB if force_full is None else force_full))
    n=h[20]+(2*layers if cpu else 0)+(h[20]+layers if full else 0)
    fill=[align(align(4096+n*INST.size,4096)+h[15],4096)]
    def place(size):
        if not 0<size<=256*MIB:
            raise ValueError('invalid tile group')
        start=align(fill[-1],1024)
        if start+size>256*MIB:
            fill.append(0)
            start=0
        fill[-1]=start+size
        if len(fill)>24:
            raise ValueError('too many arenas')
    for pc,inst in enumerate(ops):
        if inst[0]!=2:
            continue
        n,k,offset,tile=inst[4:8]
        size=n//32*tile
        if n%32 or offset+size>h[17]:
            raise ValueError('tile range')
        if pc%11 in (7,8,10):
            if (n,k)!=((dim,ffn) if pc%11==10 else (ffn,dim)) or size*cpu%ffn:
                raise ValueError('feed-forward layout')
            suffix=size*cpu//ffn
            if not full:
                size-=suffix
            elif pc%11==10:
                place(size-suffix)
                size=suffix
        place(size)
    image=sum(align(f,65536) for f in fill)
    free=LIMIT-image-kv-9*MIB
    return dict(slots=ctx,cpu_percent=percent,cpu_neurons=cpu,full_prefill=full,
                weight_arenas=len(fill),image_mib=image/MIB,kv_mib=kv/MIB,
                workspace_mib=9,headroom_mib=free/MIB,within_budget=free>=0)

def audit(folder):
    result={}
    for name,file in [('llama','one.hex2'),('q25','q25/model.hex2'),('q3','q3/model.hex2')]:
        model=read(folder/file)
        result[name]=[estimate(model,4096)]
        if name!='q3':
            log=(folder/'windows'/name/'control/device.log').read_text()
            r=result[name][0]
            assert f"Q8_0 KV {r['kv_mib']:.6f} MiB" in log
            assert f"DSP image {r['image_mib']:.6f} MiB" in log
        else:
            for ctx in (128,512,2048,8192):
                result[name].append(estimate(model,ctx))
            result[name].extend([estimate(model,4096,p) for p in (0,10,15,25)])
            result[name].append(estimate(model,4096,force_full=True))
    return result

if __name__=='__main__':
    print(json.dumps(audit(Path('local')),indent=2))
