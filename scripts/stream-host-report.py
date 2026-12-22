"""Summarize complete synthetic event runs after exact comparison."""
import csv
from pathlib import Path
from statistics import median
import sys

d=Path(sys.argv[1])
ref=(d/'a-control-0.bin').read_bytes()
if len(ref)!=132*1536*4:
    raise ValueError('reference size')
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('delay_us round mode median_us after_signal_us p95_us throughput_ratio'.split())
for delay in (0,30):
    for side in ('a','b'):
        for mode in ('control','hint','chunk','both'):
            tag=f'{side}-{mode}-{delay}'
            if (d/(tag+'.bin')).read_bytes()!=ref or (d/tag/'exit').read_text().strip()!='0':
                raise ValueError(tag)
            times=[]
            signal=[]
            with (d/tag/'out').open() as f:
                for row in csv.DictReader(f):
                    if int(row['step'])!=len(times)+1 or int(row['delay_us'])!=delay:
                        raise ValueError('step')
                    t=float(row['elapsed_us'])
                    a=float(row['after_signal_us'])
                    if not (0<a<=t<1e6 and t+0.001>=a+delay):
                        raise ValueError(row)
                    times.append(t)
                    signal.append(a)
            if len(times)!=128:
                raise ValueError('incomplete series')
            if mode=='control':
                base=sum(times)
            out.writerow([delay,side,mode,round(median(times),3),round(median(signal),3),
                          sorted(times)[121],round(base/sum(times),4)])
