"""Offline routing for a verified prompt and shape. Never starts a backend."""
import argparse
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys

from leaderboard import collect, DATA


@dataclass(frozen=True)
class Key:
    model: str
    prompt: str
    hardware: str
    inputs: int
    outputs: int
    backend: str
    revision: str


@dataclass(frozen=True)
class Record:
    first_ms: float
    decode_ts: float
    exact_ids: int

    def valid(self, outputs):
        return self.exact_ids==outputs+1 and all(math.isfinite(x) and x>0 for x in (self.first_ms,self.decode_ts))


def build(league):
    groups={}
    for row in collect(league):
        if row['metric'] not in ('first token','decode 64'):
            continue
        prompt=json.loads((DATA/row['source']).read_text())['prompt_sha256']
        if not re.fullmatch('[0-9a-f]{64}',prompt) or row['quality']!='65 IDs matched':
            raise ValueError('unverified paired cohort')
        key=Key(row['sha256'],prompt,'X2-90 Linux',512,64,row['backend'],row['revision'])
        group=groups.setdefault(key,{})
        if row['metric'] in group:
            raise ValueError('duplicate phase')
        group[row['metric']]=row['median']
    return {key:Record(row['first token'],row['decode 64'],65) for key,row in groups.items()}


def recommend(registry, requested, transfers):
    """Transfers map directed pairs of exact keys to measured (ms, matching IDs)."""
    if not requested:
        raise ValueError('no requested backends')
    if len({(k.model,k.prompt,k.hardware,k.inputs,k.outputs) for k in requested})!=1:
        raise ValueError('different workloads')
    valid=[k for k in requested if k in registry and registry[k].valid(k.outputs)]
    if not valid:
        raise ValueError('no exact workload and revision with verified generation')
    options=[]
    for p in valid:
        for g in valid:
            if p==g:
                ms=0
            elif (p,g) in transfers:
                ms,ids=transfers[p,g]
                if ids!=g.outputs+1 or not math.isfinite(ms) or ms<0:
                    continue
            else:
                continue
            total=registry[p].first_ms+ms+1000*g.outputs/registry[g].decode_ts
            options.append((total,p,g,ms))
    return min(options,key=lambda x:x[0])


class Unavailable(Exception):
    """Only an absent library or unsupported configuration before device access."""


def prepare(registry, plan, cpu, preflight, safety):
    # Both choices must have evidence for exactly this workload.
    if not cpu.backend.startswith("CPU "):
        raise ValueError("invalid fallback backend")
    recommend(registry,[plan,cpu],{})
    recommend(registry,[plan],{})
    recommend(registry,[cpu],{})
    safety()
    try:
        preflight(plan)
    except Unavailable:
        if plan==cpu:
            raise
        safety()
        preflight(cpu)
        plan=cpu
    safety()
    return plan


def report(registry):
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('model_sha256 prompt_sha256 hardware inputs extra_ids backend revision matched_ids first_ms decode_ts estimated_ms joules_per_token selected'.split())
    for digest in sorted({k.model for k in registry}):
        keys=[k for k in registry if k.model==digest]
        _,p,g,_=recommend(registry,keys,{})
        for k in sorted(keys,key=lambda x:recommend(registry,[x],{})[0]):
            r=registry[k]
            out.writerow([k.model,k.prompt,k.hardware,k.inputs,k.outputs,k.backend,k.revision,
                          r.exact_ids,r.first_ms,r.decode_ts,round(recommend(registry,[k],{})[0],3),
                          '',int(k==p==g)])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('league',type=Path)
    report(build(parser.parse_args().league))
