"""CPU-only cache precision experiment on first-position K/V projections."""
from pathlib import Path
import csv,sys
import numpy as np

def encode(x,high):
    data=np.asarray(x,dtype='<f4').reshape(-1,32)
    if not np.isfinite(data).all():raise ValueError('invalid projection')
    if high:return data.astype('<f2').tobytes()
    peak=np.abs(data).max(axis=1,keepdims=True)
    inv=np.divide(127.,peak,out=np.zeros_like(peak),where=peak>1e-7)
    y=data*inv
    codes=np.clip(np.trunc(y+np.copysign(np.float32(.5),y)),-127,127).astype('i1')
    scales=(peak*np.float32(1/127)).astype('<f2')
    return codes.tobytes()+scales.tobytes()

def decode(data,high,n):
    if n%32 or len(data)!=n//32*(64 if high else 34):raise ValueError('size')
    if high:return np.frombuffer(data,'<f2').astype('<f4')
    codes=np.frombuffer(data,'i1',n).reshape(-1,32)
    scales=np.frombuffer(data,'<f2',offset=n).astype('<f4')
    return (codes*scales[:,None]).ravel()

def main():
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow('case source projection bytes_q8 bytes_f16 nmse_q8 nmse_f16'.split())
    for case in ('control','prose','code'):
        for i,source in enumerate(('gemv','hmx')):
            for pc,projection in ((288,'key'),(289,'value')):
                path,=Path('local/trace').glob(f'{case}-*/pc{pc}-{i}.bin')
                x=np.fromfile(path,'<f4')
                assert x.shape==(256,)
                err=[]
                for high in (False,True):
                    data=encode(x,high)
                    y=decode(data,high,len(x))
                    assert np.isfinite(y).all() and np.array_equal(decode(encode(np.zeros_like(x),high),high,len(x)),np.zeros_like(x))
                    err.append(float(np.sum((x-y)**2)/np.sum(x*x)))
                w.writerow([case,source,projection,len(encode(x,False)),len(encode(x,True)),*err])
if __name__=='__main__':main()
