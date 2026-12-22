"""Pinned 64-token unstaged PC layout. Use only with the observed zero-CPU-share image."""
from address_budget import align,read
from pathlib import Path
import csv
import sys

GRANT=8388608
PAGE=4096


def layout(header,ops,slots,bias_alias):
    if header[2:8]!=(28,1536,8960,12,2,128) or slots not in (2,3,4):
        raise ValueError('unsupported model')
    _,dim,ffn,heads,groups,hd=header[2:8]
    m=64
    q=heads*hd
    kv=groups*hd
    base=align(header[15],PAGE)+PAGE
    shared=base+m*dim*4
    gate=m*ffn*2
    c=shared+max(gate,m*(q+2*kv)*4)
    kv_start=c+m*dim*2
    kv_bytes=2*(align(512*kv,PAGE)+align(512*(kv//16),PAGE))
    a=max(shared+2*gate,kv_start+kv_bytes)
    end=a+m*dim*2
    bias=a if bias_alias else end
    first=end+(0 if bias_alias else PAGE)
    # Closed phase intervals represent simultaneous live regions, including DMA.
    # 0 init, 1 projections, 2 attention, 3 output, 4 gate/up, 5 SwiGLU, 6 down.
    regions=[('fixed',0,base,0,6),('x',base,shared,0,6),
             ('qkv',shared,shared+m*(q+2*kv)*4,1,2),
             ('kv',kv_start,kv_start+kv_bytes,0,2),
             ('projection',c,kv_start,1,1),('output',c,kv_start,3,3),
             ('gate',shared,shared+gate,4,6),('up',shared+gate,shared+2*gate,4,5),
             ('down',c,kv_start,6,6),('bias',bias,bias+256,0,0),
             ('a',a,end,1,4)]
    matrices=[(x[4]//32,x[5]*64,x[7]) for x in ops if x[0]==2]
    if len(matrices)!=196 or any(n<=0 or t<=0 or b<=0 for n,t,b in matrices):
        raise ValueError('bad instructions')
    # Conservative online attention workspace for at least one KV head.
    mq=heads//groups*2
    att=m*q*2+(2*(hd//32)+mq)*16*2048+mq*(hd//32)*4096+align(mq*32*3*4,PAGE)
    for e in range((GRANT-first)//131072*65536,0,-65536):
        if 2*e<att or e<max(t for _,t,_ in matrices):
            continue
        stride=align(max(min(n,e//t)*b for n,t,b in matrices),PAGE)
        ring=first+2*e+(PAGE if not e&(e-1) else 0)
        if ring+slots*stride<=GRANT:
            break
    else:
        raise ValueError('insufficient memory')
    for label,lo,hi in [('e0',first,first+e),('e1',ring-e,ring)]:
        regions.extend([(label,lo,hi,1,1),(label,lo,hi,3,4),(label,lo,hi,6,6)])
    regions.extend([('attention',first,first+2*e,2,2),('ring',ring,ring+slots*stride,0,6)])
    verify(regions)
    chunks=[]
    for n,t,b in matrices:
        count=min(stride//b,e//t)
        num=(n+count-1)//count
        per=(n+num-1)//num
        parts=[min(n-i,per) for i in range(0,n,per)]
        if sum(parts)!=n or max(parts)*b>stride or max(parts)*t>e:
            raise ValueError('invalid split')
        chunks.append(parts)
    return regions,e,ring,stride,chunks


def verify(regions):
    for i,(name,lo,hi,begin,end) in enumerate(regions):
        if not (0<=lo<hi<=GRANT and 0<=begin<=end<=6):
            raise ValueError('invalid lifetime')
        for other,x,y,u,v in regions[:i]:
            if max(x,lo)<min(y,hi) and max(begin,u)<=min(end,v):
                raise ValueError((name,other))


def audit():
    model=read(Path('local/q25/model.hex2'))
    with Path('results/live-ring.csv').open() as f:
        measured=[r for r in csv.DictReader(f) if int(r['prefill'])]
    if len(measured)!=6:
        raise ValueError('missing trace')
    for slots in (2,3,4):
        for alias in (0,1):
            regions,e,ring,stride,chunks=layout(*model,slots,alias)
            if slots==2 and not alias:
                for row in measured:
                    expected=[GRANT,ring,stride,slots,0]
                    # The pump can issue slots chunks beyond the current matmul.
                    expected[-1]=slots if int(row['pc'])==0 else len(chunks[0])+slots
                    if list(map(int,(row[k] for k in ('grant','ring','slot','count','chunks'))))!=expected:
                        raise ValueError('trace mismatch')
            sizes=[sum(y-x for _,x,y,b,d in regions if b<=i<=d) for i in range(7)]
            yield slots,alias,e,ring,stride,GRANT-ring-slots*stride,sum(map(len,chunks)),*sizes


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('slots bias_alias e_bytes ring stride headroom chunks init qkv attention out gate_up swiglu down'.split())
    out.writerows(audit())
