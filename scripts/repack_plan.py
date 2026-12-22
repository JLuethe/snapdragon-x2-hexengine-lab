"""Qwen3-8B Q4_K_M byte model. No model access or tensor allocation."""
import csv
import re
import sys
from pathlib import Path

LAYOUT = dict(attn_q=(4096,4096), attn_k=(4096,1024), attn_v=(4096,1024),
              attn_output=(4096,4096), ffn_gate=(4096,12288),
              ffn_down=(12288,4096), ffn_up=(4096,12288))
HEAVY = {0,1,2,3,6,9,12,15,18,21,24,27,30,31,32,33,34,35}


def tensors():
    yield -1,'output',4096,151936,6
    for i in range(36):
        for name,(k,m) in LAYOUT.items():
            bits = 6 if name in ('attn_v','ffn_down') and i in HEAVY else 4
            yield i,name,k,m,bits


def verify(log):
    lines = re.findall(r'repack tensor (\S+)\.weight with q([46])_K_8x8',log)
    expected = [(f'blk.{i}.{name}' if i>=0 else name,str(q)) for i,name,k,m,q in tensors()]
    if len(lines) not in (252,253) or lines != expected[:len(lines)]:
        raise ValueError('unexpected repack trace')
    if '4454.17 MiB' not in log:
        raise ValueError('verify buffer size')


def budget():
    total = peak = 0
    for i,name,k,m,q in tensors():
        size = k*m//256 * {4:144,6:210}[q]
        total += size
        peak = max(peak,total+size)
        if i<0 or name=='ffn_up':
            yield i,total,2*total,peak,total//32


if __name__=='__main__':
    if len(sys.argv)>1:
        verify(Path(sys.argv[1]).read_text())
    rows=list(budget())
    if round(rows[-1][1]/2**20,2)!=4454.17:
        raise ValueError('size mismatch')
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('layer packed_bytes retained_source_plus_packed one_source_peak scaled_packed_bytes'.split())
    out.writerows(rows)
