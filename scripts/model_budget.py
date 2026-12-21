"""Screen full-model reproductions without launching or probing a device."""
import argparse
from pathlib import Path
import sys

from inference import local_gguf
from guard import GIB


def screen(weights, available, backend, scratch, extra_copy):
    # No sharing assumed across CPU reference and accelerated contexts.
    if weights<=0 or available<=0 or scratch<0 or extra_copy<0:
        raise ValueError("invalid budget")
    if backend not in ("cpu","opencl","vulkan"):
        raise ValueError("unknown backend")
    total=weights*(1 if backend=="cpu" else 2)+scratch+extra_copy
    limit=min(33*GIB,available-6*GIB)
    return total,limit,"reject" if total>=limit-GIB else "needs supervised preflight"


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("models",nargs="+",type=Path)
    args=p.parse_args()
    available=int(next(line.split()[1] for line in Path("/proc/meminfo").read_text().splitlines()
                       if line.startswith("MemAvailable:")))*1024
    print("architecture,backend,weights_bytes,estimate_bytes,ceiling_bytes,status")
    for path in args.models:
        rows,size,meta=local_gguf(path)
        for mode in ("cpu","opencl","vulkan"):
            estimate,limit,status=screen(size,available,mode,4*GIB,size if mode=="opencl" else 0)
            print(meta['general.architecture'],mode,size,estimate,limit,status,sep=",")
