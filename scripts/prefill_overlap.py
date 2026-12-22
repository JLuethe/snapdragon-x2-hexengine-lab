"""Analytical pipeline bounds for the observed prefill program, in arbitrary work units."""
from vtcm_lifetime import layout,read,Path
import csv
import sys


def schedule(plan,slots,dma,hvx,hmx,overlap):
    # One serialized DMA engine feeds a finite ring. HVX and HMX are independent.
    # Weight slot becomes free after unpack. Alternate E halves until HMX completes.
    free=[0]*slots
    ends=[0,0]
    cursor=0
    jobs=[]
    for parts,unit in plan:
        for i,n in enumerate(parts):
            j=len(jobs)
            start=max(cursor,free[j%slots])
            cursor=start+n*unit*dma
            ready=max(cursor,ends[j%2],jobs[-1][0] if jobs else 0)
            if i==0 or not overlap:
                ready=max(ready,max(ends))
            unpack=ready+n*unit*hvx
            free[j%slots]=unpack
            finish=max(unpack,max(ends))+n*unit*hmx
            ends[j%2]=finish
            jobs.append((unpack,finish))
    return max(ends)


def sweep():
    h,ops=read(Path('local/q25/model.hex2'))
    weights=[o[5]//256 for o in ops if o[0]==2]
    for slots in (2,3,4):
        *_,chunks=layout(h,ops,slots,False)
        if len(chunks)!=len(weights):
            raise ValueError('shape')
        plan=list(zip(chunks,weights))
        for dma,hvx,hmx in [(1,2,3),(1,3,2),(2,2,2),(3,2,1)]:
            a=schedule(plan,slots,dma,hvx,hmx,False)
            b=schedule(plan,slots,dma,hvx,hmx,True)
            if not 0<b<=a:
                raise ValueError('invalid pipeline')
            yield slots,dma,hvx,hmx,a,b,round(a/b,4)


if __name__=='__main__':
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('slots dma_cost unpack_cost dot_cost serialized_units pipelined_units ratio'.split())
    w.writerows(sweep())
