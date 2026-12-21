"""Read a bounded prefix of a local GGUF without evicting pages or modifying it."""
import argparse
import csv
import os
from pathlib import Path
import sys
import time

MiB=1<<20
p=argparse.ArgumentParser()
p.add_argument('model',type=Path)
p.add_argument('--mib',type=int,required=True)
p.add_argument('--rate',type=int,default=160)
a=p.parse_args()
if not 1<=a.rate<=256 or not 1<=a.mib<=20000 or not a.model.is_file():
    p.error('expected a regular model and bounded size/rate')
with a.model.open('rb',buffering=0) as f:
    st=os.fstat(f.fileno())
    if f.read(4)!=b'GGUF':
        raise ValueError('unexpected file')
    limit=min(st.st_size,a.mib*MiB)
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['bytes','elapsed_s','read_s','max_chunk_s','physical_read_bytes'])
    total=0
    io=lambda:int(next(s.split()[1] for s in Path('/proc/self/io').read_text().splitlines() if s.startswith('read_bytes:')))
    initial=io()
    start=time.monotonic()
    busy=worst=0.
    while total<limit:
        n=min(4*MiB,limit-total)
        t=time.monotonic()
        if len(os.pread(f.fileno(),n,total))!=n:
            raise ValueError('short read')
        spent=time.monotonic()-t
        total+=n
        worst=max(worst,spent)
        busy+=spent
        time.sleep(max(0,n/(a.rate*MiB)-spent))
        if total%(256*MiB)==0 or total==limit:
            w.writerow([total,round(time.monotonic()-start,4),round(busy,4),round(worst,4),io()-initial])
            sys.stdout.flush()
    if os.fstat(f.fileno()).st_mtime_ns!=st.st_mtime_ns:
        raise ValueError('model changed during read')
