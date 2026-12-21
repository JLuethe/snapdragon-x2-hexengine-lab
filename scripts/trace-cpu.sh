#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
d=local/cpu-rows
mkdir "$d"
run(){ python3 scripts/guard.py --stop-c 72 --seconds 60 --growth-gib 1 -- "$@"; }
run taskset -c 0 c++ -O3 -Wall -std=c++17 -I"$LAB_LIB/../include" scripts/greedy.cpp -L"$LAB_LIB" -Wl,-rpath,"$LAB_LIB" -lllama -lggml-base -lggml -o "$d/greedy"
run env X2_TRACE_DIR="$d" LD_LIBRARY_PATH="$LAB_LIB:$RPC" uclampset -m 0 -M 480 taskset -c 0-11 "$d/greedy" local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf local/trace/control-0/input.ids cpu 1 q8 <<<gq >"$d/tokens" 2>"$d/cpu.log"
tail -1 "$d/cpu.log"
