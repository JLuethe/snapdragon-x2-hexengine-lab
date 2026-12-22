import csv
import hashlib
from pathlib import Path
import sys
import math
d=Path(sys.argv[1])
ref=(d/'stock/out').read_bytes()
if len(ref.splitlines())!=1024 or not all(math.isfinite(float.fromhex(x.decode())) for x in ref.splitlines()):
    raise ValueError('invalid stock logits')
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow('mode repacks advice_success logits sha256 service_peak_bytes'.split())
for mode in ('stock','off','on','validate','copy'):
    run=d/mode
    text=(run/'log').read_text()
    n=text.count('source advice returned success')
    count=text.count('repack: repack')
    if (run/'exit').read_text().strip()!='0' or (run/'out').read_bytes()!=ref:
        raise ValueError(mode)
    if count!=15 or 'source advice failed' in text or n!=(15 if mode=='on' else 0):
        raise ValueError('wrong path')
    out.writerow([mode,count,n,1024,hashlib.sha256(ref).hexdigest(),int((run/'memory-peak').read_text())])
