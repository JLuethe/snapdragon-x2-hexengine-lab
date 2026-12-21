#!/usr/bin/env bash
set -euo pipefail
b="$V1/build/bin"
bash scripts/isolated-run.sh "$N/suffix-build" 2 1 30 taskset -c 0 c++ -O2 -Wall -std=c++17 \
    -I"$V1/llama.cpp/include" -I"$V1/llama.cpp/ggml/include" scripts/rollback.cpp \
    -L"$b" -Wl,-rpath,"$b" -lllama -lggml -lggml-base -o "$N/suffix"
bash scripts/isolated-run.sh "$N/suffix-test" 5 1 60 taskset -c 6,7 uclampset -m 0 -M 340 \
    "$N/suffix" local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf
