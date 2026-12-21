"""Import a time-aligned external USB-C meter trace for project_history.py."""
import argparse,csv,json,re,math
from project_history import efficiency,verified_energy

def read(stream,duration):
    rows=csv.DictReader(stream)
    if rows.fieldnames!=['seconds','volts','amps']:raise ValueError('expected seconds,volts,amps')
    samples=[]
    for row in rows:
        t,v,i=map(float,row.values())
        if not (math.isfinite(v) and math.isfinite(i) and v>0 and i>=0):raise ValueError('invalid power')
        samples.append([t,v*i])
    if not samples or samples[0][0]!=0 or samples[-1][0]!=duration:raise ValueError('unmatched interval')
    efficiency(1,samples)
    return samples

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('trace',type=argparse.FileType())
    p.add_argument('duration',type=float)
    p.add_argument('tokens',type=int)
    p.add_argument('model_sha256')
    p.add_argument('protocol')
    p.add_argument('backend')
    p.add_argument('--sync',required=True,type=argparse.FileType())
    a=p.parse_args()
    if not re.fullmatch('[0-9a-f]{64}',a.model_sha256) or a.tokens<1 or not a.protocol or not a.backend:p.error('invalid run metadata')
    sync=json.load(a.sync)
    run=dict(source='external',model_sha256=a.model_sha256,protocol=a.protocol,
             backend=a.backend,tokens=a.tokens,duration=a.duration,samples=read(a.trace,a.duration))
    for key in ('period_s','host_seconds','battery_state','calibration'):
        run[key]=sync[key]
    run['joules_per_token']=1/verified_energy(run)
    print(json.dumps([run],allow_nan=False))
