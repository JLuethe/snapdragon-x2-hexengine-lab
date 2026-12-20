"""Analytic lower bounds, not device measurements. Input byte rates use decimal GB/s."""
import json
from math import ceil

MIB = 2**20


def kv(rows,layers,width):
    def plane(stride):
        return ceil(rows*stride/4096)*4096
    return layers*2*(plane(width)+plane(width//16))


def context(weight_mib,layers,width,reserve):
    space=(3840-weight_mib-9-reserve)*MIB
    return max((n for n in range(128,49153,32) if kv(n,layers,width)<=space),default=0)


def split(total,cpu,dsp,ddr):
    # Ideal equal finish for fully divisible work. A shared bus caps aggregate rate.
    share=cpu/(cpu+dsp)
    def estimate(f):
        return total*MIB/1e6*max(f/cpu,(1-f)/dsp,1/ddr)
    return dict(cpu_gbs=cpu,dsp_gbs=dsp,ddr_gbs=ddr,equal_finish_fraction=share,
                ideal_ms=estimate(share),at_20_percent_ms=estimate(.2))


def tile(dim,width):
    full,tail=divmod(dim,width)
    assert sum(min(width,dim-i) for i in range(0,dim,width))==dim
    return dict(dim=dim,width=width,full=full,tail=tail,padding=(-dim)%width)


models={'llama':(524.3125,16,512),'qwen2':(770.25,28,256),
        'qwen3_inferred':(3710-306-9,36,1024)}
print(json.dumps(dict(
    max_context_by_extra_reserve_mib={name:{r:context(*m,r) for r in (0,64,128,256)}
                                      for name,m in models.items()},
    split_524_mib=[split(524,c,d,b) for c in (30,60) for d in (110,160) for b in (146,190)],
    tails=[tile(n,k) for n in (1536,2048,8192,8960,12288,128256,151936) for k in (32,128,256)]),
    indent=2))
