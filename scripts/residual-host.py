"""Extend only the private selective host after mailbox instrumentation."""
from pathlib import Path
import sys

path = Path(sys.argv[1])
src = path.read_text()
start = src.index('if(n_prompt!=64 || prompt[0]==prompt[1]')
end = src.index('trace_end:',start)
block = src[start:end]
for old,new,count in [
    ('"291,292,291,292,291,292"', '"291,292,296,291,292,296,291,292,296"',1),
    ('i >= 8 || end == list','i >= 9 || end == list',1),
    ('i/2', 'i/3',3),
]:
    if block.count(old)!=count:
        raise ValueError(f'unexpected selective host around {old}')
    block = block.replace(old,new)
path.write_text(src[:start]+block+src[end:])
