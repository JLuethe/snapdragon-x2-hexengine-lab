#!/usr/bin/env bash
# Guard this whole script. Exit before any remote session or allocation.
set -euo pipefail
d=local/ring
mkdir "$d"
cp -a local/two/{host,include,dsp} "$d/"
python3 - <<'PY'
from pathlib import Path
p=Path('local/ring/host/hex2_main.c')
s=p.read_text()
i=s.index('    rpcmem_init();')
s=s[:i]+s[s.index('    double t_ld',i):]
key='    im->n = arena + 1U;'
assert s.count(key)==1
s=s.replace(key,r'''    for (uint32_t pc=0; pc<n; ++pc) {
        if (prog[pc].op==HEX2_OP_MATMUL)
            printf("tiles %u %u\\n",prog[pc].n/HEX2_TILE_ROWS,prog[pc].tile_bytes);
    }
    exit(0);
'''.replace(r'\\n',r'\n')+key)
p.write_text(s)
PY
sh "$d/host/build.sh"
for share in 0.15625 0.2 0.21875; do
    LD_LIBRARY_PATH="$RPC" HEX2_CPU_FRAC=$share HEX2_PROMPT_IDS=local/q25/64.ids "$d"/host/hex2_main \
        local/q25/model.hex2 local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf 1 --ctx 4096 >"$d/$share.log"
done
