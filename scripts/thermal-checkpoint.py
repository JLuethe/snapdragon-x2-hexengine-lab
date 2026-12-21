"""Publish only guard events, with no partial performance measurements."""
import json
from pathlib import Path
import re

def event(name):
    log=Path('local/stream',name+'.log').read_text()
    preflight=re.search(r'Preflight (\d+) sensors, ([\d.]+) C, ([\d.]+) GiB free',log)
    peak=re.search(r'Sampled peak ([\d.]+) C, elapsed ([\d.]+) s',log)
    assert 'Stopped.' in log and not Path('local/stream',name+'.ok').exists()
    return dict(name=name,sensors=int(preflight[1]),start_c=float(preflight[2]),free_gib=float(preflight[3]),
                peak_c=float(peak[1]) if peak else None,elapsed=float(peak[2]) if peak else None,
                telemetry_blocks=log.count('HexEngine v2 telemetry'),reason=log.split('Stopped.')[-1].strip())
print(json.dumps([event('b-prime'),event('sustained-steady')],indent=2))
