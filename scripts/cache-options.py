"""Compare recorded K/V reconstruction metrics and payload size before page padding."""
import csv
from pathlib import Path
from statistics import mean
import sys

base = Path(__file__).resolve().parents[1]/'results'
samples = list(csv.DictReader((base/'kv-replay.csv').open()))
assert len({(r['case'],r['source'],r['projection']) for r in samples}) == len(samples) == 12
writer = csv.writer(sys.stdout,lineterminator='\n')
writer.writerow('layers tokens fp16 extra_bytes mean_plane_nmse gain_per_extra_row_byte'.split())
for layers in [1,4,28]:
    for n in [256,1024,4096,8192]:
        control = mean(float(r['nmse_q8']) for r in samples)
        for mode in [(),('key',),('value',),('key','value')]:
            err = mean(float(r['nmse_f16' if r['projection'] in mode else 'nmse_q8']) for r in samples)
            extra = sum(int(r['bytes_f16'])-int(r['bytes_q8']) for r in samples
                        if r['projection'] in mode)//6
            writer.writerow([layers,n,'+'.join(mode) or 'neither',layers*n*extra,err,
                             (control-err)/extra if extra else ''])
