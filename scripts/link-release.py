"""Relink one private library without writing to the pinned build."""
from pathlib import Path
import shlex
import subprocess
import sys

src=Path(sys.argv[1]).resolve()/'build/src'
d=Path(sys.argv[2]).resolve()
cmd=shlex.split((src/'CMakeFiles/llama.dir/link.txt').read_text())
cmd=[x for x in cmd if not x.startswith('-Wl,--dependency-file=')]
obj='CMakeFiles/llama.dir/llama-model-loader.cpp.o'
if cmd.count(obj)!=1 or cmd.count('-o')!=1 or '-shared' not in cmd:
    raise ValueError('unexpected link command')
cmd[cmd.index(obj)]=str(d/'loader.o')
cmd[cmd.index('-o')+1]=str(d/'libllama.so.1')
subprocess.run(cmd,cwd=src,check=True)
