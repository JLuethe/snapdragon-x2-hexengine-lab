"""Read public scalar records from sibling projects. Never export raw prompts or logs."""
import csv
import os
import html
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LOW={'ms','μs','PPL','KiB','bytes','NMSE'}
def numbers(values):
    result=list(map(float,values))
    if not result or not all(math.isfinite(x) and x>=0 for x in result):
        raise ValueError('invalid measurement')
    return result

def efficiency(tokens,samples):
    """External meter samples [seconds, watts] spanning the exact measured interval."""
    p=[numbers(pair) for pair in samples]
    if len(p)<2 or not math.isfinite(tokens) or tokens<=0 or any(len(a)!=2 for a in p):
        raise ValueError('incomplete interval')
    joules=0
    for (a,x),(b,y) in zip(p,p[1:]):
        if b<=a: raise ValueError('meter clock')
        joules+=(b-a)*(x+y)/2
    if not math.isfinite(joules) or joules<=0: raise ValueError('meter energy')
    return tokens/joules

def verified_energy(run):
    """Validate calibration metadata, clock alignment and battery state before ranking."""
    if not isinstance(run.get('calibration'),str) or not run['calibration'].strip():
        raise ValueError('missing calibration receipt')
    samples=run['samples']
    times=run['host_seconds']
    states=run['battery_state']
    period=run['period_s']
    if not math.isfinite(period) or period<=0 or len(times)!=len(samples) or len(states)!=len(samples):
        raise ValueError('incomplete telemetry')
    if len(samples)<2 or times[0]!=0 or samples[0][0]!=0 or times[-1]!=run['duration']:
        raise ValueError('misaligned interval')
    if any(s not in ('Full','Not charging') or s!=states[0] for s in states):
        raise ValueError('battery state changed or battery active')
    tolerance=min(.02,period*.1)
    for i,((meter,_),host) in enumerate(zip(samples,times)):
        if not math.isfinite(host) or abs(meter-host)>tolerance:
            raise ValueError('clock drift')
        if i and not 0<host-times[i-1]<=1.5*period:
            raise ValueError('missing or unordered sample')
    return efficiency(run['tokens'],samples)

def regression(before,now,unit):
    if unit=='correct':return now<before
    if unit in LOW:return now>before*1.05
    if unit in ('tok/s','tok/J'):return now<before*0.95
    raise ValueError(unit)

def rows(file):
    with file.open() as f: yield from csv.DictReader(f)
def collect(o,v,i,q,g):
    for r in rows(ROOT/'results/league.csv'):
        yield ('Lab',r['model'],r['sha256'],r['backend'],r['protocol'],r['metric'],r['unit']),r['median']
    for r in rows(o/'results/overnight/vulkan.csv'):
        key=('Turnip',r['revision'],'Llama 1B Q4_0','pp'+r['prompt'],'t4 FA','tok/s')
        yield key,statistics.median(numbers(r[x] for x in ('rep1','rep2','rep3')))
    for r in rows(o/'results/overnight/paired.csv'):
        if r['experiment']=='vulkan':
            key=('Turnip',r['mode'],'Llama 1B Q4_0','pp'+r['tokens'],'t4 FA','tok/s')
        else:
            key=('SME',r['experiment'],r['mode'].split('-')[1],'Llama 1B Q4_0','pp128 t4 cap380','tok/s')
        yield key,statistics.median(numbers(r[x] for x in 'abc'))
    hybrid=defaultdict(list)
    for r in rows(o/'results/overnight/hybrid64.csv'):
        if int(r['round'])>0:
            for key,unit in [('gpu_ms','ms'),('transfer_ms','ms'),('pp_nmse','NMSE'),('next_nmse','NMSE')]:
                hybrid[r['mode'],key,unit].append(float(r[key]))
    for (mode,key,unit),series in hybrid.items():
        if len(series)!=3:raise ValueError('incomplete hybrid cohort')
        yield ('Handoff',mode,'Llama 1B Q4_0 64 IDs',key,unit),statistics.median(numbers(series))
    for file in ('fused-model','vk-acc'):
        results=defaultdict(list)
        for r in rows(o/f'results/overnight/{file}.csv'):
            if int(r['round'])>0:
                for field,unit in [('gpu_ms','ms'),('pp_nmse','NMSE'),('next_nmse','NMSE')]:
                    results[file,r['mode'],field,unit].append(r[field])
        for key,series in results.items():
            if len(series)!=3: raise ValueError('incomplete precision measurements')
            yield key,statistics.median(numbers(series))
    for r in rows(o/'results/overnight/stream.csv'):
        mode=r['run'].split('-')[1]
        key=('SME',r['folder'],mode,'Llama pp128 cores '+r['cores'],'tok/s')
        yield key,statistics.median(numbers(r[k] for k in 'abc'))
    for model,cores in [('q40','0-3'),('q4km','6-9')]:
        route=defaultdict(list)
        for r in rows(i/f'benchmarks/route-{model}.csv'):
            if int(r['round'])==0:continue
            if int(r['changed_logits']) or int(r['tokens'])!=32:
                raise ValueError('invalid direct-route comparison')
            route[r['case'],r['route']].append(r['tok_s'])
        if len(route)!=4:raise ValueError('incomplete direct-route cohort')
        for (case,on),series in route.items():
            if len(series)!=2:raise ValueError('need paired route samples')
            yield ('Inkling',model,'cores '+cores,['prose','code'][int(case)],
                   ['control','direct'][int(on)],'tg32','tok/s'),statistics.mean(numbers(series))
    for row in rows(o/'results/fanout.csv'):
        for metric,unit in [('warm_median_ms','ms'),('pp_nmse','NMSE'),('next_nmse','NMSE')]:
            yield ('OpenCL packed inputs',row['case'],row['fusion'],'15 layers pp64',metric,unit),row[metric]
    v4=json.loads((v/'research/v4/eval.json').read_text())
    for name,unit in [('tok_s','tok/s'),('ppl','PPL'),('correct','correct'),('rss_kib','KiB')]:
        yield ('Cascade','v4','383 predictions / 4 answers t2',unit),v4[name]
    mixed=json.loads((v/'research/v3/mixed.json').read_text())['metrics']
    for name,unit in [('tok_s','tok/s'),('ppl','PPL'),('correct','correct'),('rss_kib','KiB')]:
        yield ('Cascade','per-expert','383 predictions / 4 answers t2',unit),mixed[name]
    meter=os.getenv('X2_EXTERNAL_METER')
    if meter:
        for run in json.loads(Path(meter).read_text()):
            if run['source']!='external' or not run['protocol'] or not run['model_sha256']:
                raise ValueError('external measurement metadata')
            yield ('External meter',run['model_sha256'],run['protocol'],run['backend'],'tok/J'),verified_energy(run)
    for variant,r in json.loads((v/'research/v3/eval.json').read_text()).items():
        for name,unit in [('tok_s','tok/s'),('ppl','PPL'),('correct','correct'),('rss_kib','KiB')]:
            yield ('Cascade',variant,'383 predictions / 4 answers t2',unit),r[name]
    for r in rows(i/'benchmarks/draft.csv'):
        yield ('Inkling screen',r['model'],'standalone tg16 t4 cap380','tok/s'),statistics.median(numbers(r['tg16_'+k] for k in 'abc'))
    for r in rows(q/'accelerators/async-tail-real.csv'):
        for mode in ['serial','overlap']:
            yield ('Qwen4',r['case'],mode,'tail',r['bytes'],'μs'),r[mode+'_total_us']
        yield ('Qwen4',r['case'],'tail',r['bytes'],'NMSE'),r['worst_nmse']
    for file in sorted((g/'examples').glob('cascade-*.json')):
        data=json.loads(file.read_text())
        if 'file_bytes' in data:yield ('GGUF example',file.stem,'bytes'),data['file_bytes']

def render(data):
    out=['''<!doctype html><meta charset="utf-8"><title>X2 measurement history</title>
<style>body{font:16px system-ui;max-width:1120px;margin:auto;background:#10202c;color:white;padding:32px}
article{display:grid;grid-template-columns:2fr 1fr 2fr;align-items:center;border-top:1px solid #345;padding:12px;gap:15px}
b{color:#ffb280}svg{width:100%}small{color:#a7ced7}</style>
<h1>Snapdragon X2 · measurement history</h1>
<p>Points follow run order within a matching configuration. Charts start at zero. Each series has its own scale. A single value is a baseline.</p>
<p>Flags indicate a drop over 5% in speed or efficiency, an increase over 5% in loss, latency or memory, or fewer correct answers. Review noise before drawing conclusions.</p>''']
    for key,values in sorted(data.items()):
        vals=numbers(values)
        points=' '.join(f'{5+190*j/max(1,len(vals)-1):.1f},{53-48*x/(max(vals) or 1):.1f}' for j,x in enumerate(vals))
        chart=f'<svg viewBox="0 0 200 58"><polyline points="{points}" stroke="#52d6bc" stroke-width="3" fill="none"/></svg>' if len(vals)>1 else '<small>Baseline</small>'
        flag='<b> Review</b>' if len(vals)>1 and regression(vals[-2],vals[-1],key[-1]) else ''
        label=html.escape(' · '.join(x[:10] if len(x) in (40,64) else x for x in key[:-1]))
        out.append(f'<article>{label}{chart}<span>'+ ' → '.join(f'{x:,.6g}' for x in vals)+' '+html.escape(key[-1])+flag+'</span></article>')
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    # Pass five source directories, output prefix, and optionally a previous JSON snapshot.
    if len(sys.argv) not in (7,8):raise SystemExit('project_history.py OpenCL Cascade Inkling Qwen4 GGUF output [prior.json]')
    data=defaultdict(list)
    if len(sys.argv)==8:
        for r in json.loads(Path(sys.argv[7]).read_text()):
            data[tuple(r['key'])]=numbers(r['values'])
    current=defaultdict(list)
    for key,value in collect(*map(Path,sys.argv[1:6])):
        current[key].extend(numbers([value]))
    for key,series in current.items():
        prior=data[key]
        overlap=min(len(prior),len(series))
        while overlap and prior[-overlap:]!=series[:overlap]:
            overlap-=1
        if overlap<len(series) and prior and regression(prior[-1],series[overlap],key[-1]):
            print('Review',key,prior[-1],series[overlap])
        prior.extend(series[overlap:])
    dest=Path(sys.argv[6])
    dest.with_suffix('.html').write_text(render(data))
    dest.with_suffix('.json').write_text(json.dumps([dict(key=k,values=v) for k,v in sorted(data.items())],indent=1)+'\n')
    print(len(data),'series')
