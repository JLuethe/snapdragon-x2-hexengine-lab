#!/bin/bash
set -euo pipefail
d=${1:?fresh absolute directory}
mkdir "$d"
b=$V1/build/bin
run(){ bash scripts/isolated-run.sh "$d/$1" 2 1 25 taskset -c 0 uclampset -m 0 -M 340 "${@:2}"; }
run build c++ -std=c++17 -O2 -Wall -Werror -I"$V1/llama.cpp/ggml/include" scripts/repack-probe.cpp -L"$b" -Wl,-rpath,"$b" -lggml-cpu -lggml-base -lggml -o "$d/probe"
echo policy,bytes,alloc_repack_ms,minor_faults
for policy in default disable;do
    run "$policy" "$d/probe" "$policy"
    grep -q 'synthetic.ffn_down.weight with q6_K_8x8' "$d/$policy/log"
    run "$policy-delta" python3 scripts/pressure-delta.py "$d/$policy"
    cat "$d/$policy/out"
done
