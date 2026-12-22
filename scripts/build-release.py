"""Prepare a private pinned loader experiment and compile only the changed unit."""
import difflib
import json
from pathlib import Path
import shlex
import subprocess
import sys

root=Path(sys.argv[1]).resolve()
d=Path(sys.argv[2]).resolve()
source=root/'llama.cpp'
path='src/llama-model-loader.cpp'
pin='59b716523f1ba73be12a9f0f51eb4c072b7fa523'
old=subprocess.check_output(['git','-C',source,'show',pin+':'+path],text=True)
if old!=(source/path).read_text():
    raise ValueError('unverified loader revision')
anchor='                ggml_backend_tensor_set(cur, data, 0, n_size);\n            }\n        } else {'
if old.count(anchor)!=1:
    raise ValueError('unexpected dispatch')
block="""
#if defined(__linux__)
                if (use_mmap && !check_tensors && !lmlocks && !lazy.has(cur) && cur->buffer &&
                    std::getenv("X2_DROP_REPACK_SOURCE") &&
                    std::strcmp(ggml_backend_buffer_name(cur->buffer), "CPU_REPACK") == 0) {
                    if (release_repacked_source(data, n_size) != 0) {
                        LLAMA_LOG_WARN("repack source advice failed\\n");
                    } else if (std::getenv("X2_TRACE_REPACK_SOURCE")) {
                        LLAMA_LOG_INFO("source advice returned success for %s\\n", cur->name);
                    }
                }
#endif"""
helper=Path('scripts/release-mapped.h').read_text()
new=old.replace(anchor,anchor.replace('n_size);','n_size);'+block))
new='#if defined(__linux__)\n#include <cstdlib>\n#include <cstring>\n'+helper+'#endif\n'+new
patch=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+path,'b/'+path))
(d/'release.patch').write_text(patch)
subprocess.run(['git','-C',source,'apply','--check',d/'release.patch'],check=True)
private=d/'loader.cpp'
private.write_text(new)
entries=json.loads((root/'build/compile_commands.json').read_text())
entry,=[e for e in entries if Path(e['file'])==source/path]
cmd=shlex.split(entry['command'])
cmd[cmd.index('-o')+1]=str(d/'loader.o')
cmd[cmd.index(str(source/path))]=str(private)
if any(flag in cmd for flag in ('-MD','-MMD','-MF','-MJ')):
    raise ValueError('unexpected dependency outputs')
subprocess.run(cmd,cwd=d,check=True)
