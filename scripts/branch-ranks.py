"""Read one aligned row of each saved vocabulary at the first device disagreement."""
import csv
import json
from pathlib import Path
import runpy
import sys

import numpy as np

runpy.run_path("scripts/projection-ablation.py")["test"]()
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow("case position overlap cpu_mass device_mass device_on_cpu_set cpu_on_device_set cpu_rank_of_device device_rank_of_cpu tv".split())
for row in json.loads(Path("results/branchpoint.json").read_text()):
    d = Path("local/branchpoint")/row["case"]
    pos = row["position"]
    assert (d/"verified").exists()
    def read(key):
        ids = json.loads((d/(key+".json")).read_text())["ids"]
        x = np.fromfile(d/(key+".bin"), dtype="<f4", count=151936, offset=pos*151936*4)
        assert x.size == 151936 and np.isfinite(x).all()
        p = np.exp(x.astype(float)-x.max())
        return ids[:pos], p/p.sum(), p.argsort()[-100:][::-1]
    a,p,i = read("cpu")
    b,q,j = read("0.2")
    ref = row["device"]
    tv = abs(p-q).sum()/2
    overlap = len(set(i)&set(j))
    assert a == b and len(a)==pos and i[0]==ref["cpu"] and j[0]==ref["other"]
    assert abs(tv-ref["tv"])<1e-10 and overlap==ref["top100_overlap"]
    writer.writerow([row["case"],pos,overlap,p[i].sum(),q[j].sum(),q[i].sum(),p[j].sum(),
                     1+sum(p>p[j[0]]),1+sum(q>q[i[0]]),tv])
