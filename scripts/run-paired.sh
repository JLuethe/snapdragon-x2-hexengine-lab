#!/usr/bin/env bash
# Invoke from the lab root. One guard per process including both requests.
set -euo pipefail
ulimit -c 0
: "${RPC:?FastRPC runtime}" "${ADSP_LIBRARY_PATH:?DSP libraries}" "${LAB_LIB:?b12973 libraries}"
mkdir -p local/paired
model=${1:?llama or q25}
[[ $model == llama || $model == q25 ]] || exit 2
if [[ ${2:-} == build ]]; then
    test ! -e local/greedy
    python3 scripts/guard.py --seconds 25 --growth-gib 1 -- taskset -c 0 \
        c++ -O3 -std=c++17 -Wall -Wextra -I"$LAB_LIB/../include" scripts/greedy.cpp \
        -L"$LAB_LIB" -Wl,-rpath,"$LAB_LIB" -lllama -lggml-base -lggml -o local/greedy
    exit
fi
length=512
steps=64
if [[ ${2:-} == test ]]; then length=64; steps=4; fi
case "${2:-}" in
    test|a) order=(cpu htp hex cpu-q8 hex-full) ;;
    b) order=(hex-full cpu-q8 hex htp cpu) ;;
    c) order=(htp hex cpu hex-full cpu-q8) ;;
    *) exit 2 ;;
esac
for backend in "${order[@]}"; do
    f="local/paired/$model-$length-$steps-$2-$backend"
    test ! -e "$f.log"
    start=$(date +%s)
    python3 scripts/guard.py --seconds 60 --growth-gib 1 -- python3 scripts/paired.py \
        "$model" "$backend" "$length" "$steps" >"$f.json" 2>"$f.log" || { tail -10 "$f.log"; exit 1; }
    journalctl --user -t hex2_main --since "@$start" --no-pager >"$f.journal"
    if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$f.journal"; then exit 1; fi
    if [[ $backend == htp ]]; then grep -q 'HTP0 model buffer' "$f.log"; fi
    tail -1 "$f.log"
    sleep 5
done
