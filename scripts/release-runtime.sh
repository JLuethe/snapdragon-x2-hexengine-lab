#!/bin/bash
set -euo pipefail
d=${1:?fresh absolute directory}
b=$V1/build/bin
s=$V1/llama.cpp
mkdir "$d"
run(){ bash scripts/isolated-run.sh "$d/$1" 2 1 90 taskset -c 0 uclampset -m 0 -M 340 "${@:2}"; }
run compile python3 scripts/build-release.py "$V1" "$d"
run link python3 scripts/link-release.py "$V1" "$d"
run build c++ -O2 -Wall -Werror -std=c++17 -I"$s/include" -I"$s/ggml/include" scripts/release-model.cpp -L"$b" -Wl,-rpath,"$b" -lllama -lggml-cpu -lggml-base -lggml -o "$d/probe"
run stock "$d/probe" "$d/fixture.gguf" create
for mode in off on validate copy;do
    flags=()
    if [[ $mode != off ]];then flags+=(X2_DROP_REPACK_SOURCE=1);fi
    run "$mode" env LD_LIBRARY_PATH="$d:$b" X2_TRACE_REPACK_SOURCE=1 "${flags[@]}" "$d/probe" "$d/fixture.gguf" "$mode"
    cmp "$d/stock/out" "$d/$mode/out"
    if grep -q 'source advice failed' "$d/$mode/log";then exit 1;fi
    n=$(grep -c 'source advice returned success' "$d/$mode/log" || true)
    if [[ $mode == on ]];then test "$n" -gt 0;else test "$n" = 0;fi
done
