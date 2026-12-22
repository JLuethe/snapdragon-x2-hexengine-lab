#!/bin/bash
set -euo pipefail
d=${1:?fresh absolute directory}
mkdir "$d"
b=$V1/build/bin
bash scripts/isolated-run.sh "$d/build" 2 1 25 taskset -c 0 uclampset -m 0 -M 340 \
    c++ -std=c++17 -O2 -Wall -Werror -fPIC -shared -I"$V1/llama.cpp/ggml/include" scripts/scaled-repack.cpp -L"$b" -Wl,-rpath,"$b" -lggml-cpu -lggml-base -lggml -o "$d/probe.so"
