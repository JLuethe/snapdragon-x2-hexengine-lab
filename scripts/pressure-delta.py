"""Report service counters before and after a guarded attempt, including stops."""
from pathlib import Path
import json
import sys


def counters(folder,suffix):
    values={}
    for line in (folder/f'memory.stat.{suffix}').read_text().splitlines():
        k,v=line.split()
        if k in ('pgfault','pgmajfault','pgscan','pgsteal','thp_fault_alloc','workingset_refault_file'):
            values[k]=int(v)
    for line in (folder/f'io.pressure.{suffix}').read_text().splitlines():
        scope,*fields=line.split()
        values[f'io_{scope}_us']=int(dict(f.split('=') for f in fields)['total'])
    if not {'pgfault','pgmajfault','io_some_us','io_full_us'}<=values.keys():
        raise ValueError('incomplete telemetry')
    return values


def delta(folder):
    a,b=[counters(folder,s) for s in ('before','after')]
    if a.keys()!=b.keys() or any(a[k]>b[k] for k in a):
        raise ValueError('counter drift')
    vm = folder/f'host.vmstat.before'
    host = {}
    if vm.exists():
        def read(path):
            return {k:int(v) for k,v in map(str.split,path.read_text().splitlines())}
        start,end = read(vm),read(folder/'host.vmstat.after')
        if start.keys()!=end.keys() or any(end[k]<v for k,v in start.items()):
            raise ValueError('host counter drift')
        host = {k:end[k]-v for k,v in start.items()}
    return dict(host_vmstat=host,exit=int((folder/'exit').read_text()),delta={k:b[k]-a[k] for k in a})


if __name__=='__main__':
    print(json.dumps(delta(Path(sys.argv[1])),sort_keys=True))
