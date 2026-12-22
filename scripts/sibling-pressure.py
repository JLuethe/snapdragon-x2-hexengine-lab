"""Compare sibling cgroup stall totals without recording app names or PIDs."""
import csv
from pathlib import Path
import sys
import time

from guard import memory_check


def some_us(path):
    line=(path/'memory.pressure').read_text().splitlines()[0]
    return int(line.split('total=')[1])


def sample():
    memory_check()
    current=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::/')[1]
    values={}
    # Only disjoint siblings of the service and its application slice.
    for level,scope in enumerate((current,current.parent)):
        for child in scope.parent.iterdir():
            if child==scope or not child.is_dir():
                continue
            try:
                values[level,child.stat().st_ino]=some_us(child)
            except FileNotFoundError:
                continue
    return time.monotonic(),some_us(current),some_us(current.parent),some_us(current.parent.parent),values


if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('seconds service_us slice_us user_us stable_siblings changed_groups max_sibling_us positive_siblings'.split())
    prev=sample()
    for _ in range(20):
        time.sleep(.5)
        now=sample()
        a,b=prev[-1],now[-1]
        changes=[b[key]-a[key] for key in a.keys() & b.keys() if b[key]>=a[key]]
        out.writerow([round(now[0]-prev[0],3),*(now[i]-prev[i] for i in (1,2,3)),
                      len(changes),len(a.keys()^b.keys()),max(changes,default=0),sum(x>0 for x in changes)])
        prev=now
