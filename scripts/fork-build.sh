#!/usr/bin/env bash
set -euo pipefail
d=local/branchpoint
mkdir "$d"
cp -a local/two/{host,include,dsp} "$d/"
patch -d "$d" -p1 <patches/branchpoint.patch
sh "$d/host/build.sh"
c++ -O3 -std=c++17 -Wall -Wextra -I"$LAB_LIB/../include" scripts/greedy.cpp -L"$LAB_LIB" -Wl,-rpath,"$LAB_LIB" -lllama -lggml-base -lggml -o "$d/greedy"
