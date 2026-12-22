#!/bin/bash
# One small allocation per process. Stop the matrix on the first failure.
set -euo pipefail
root=$(realpath -m "${1:?fresh output directory}")
mkdir -m 700 "$root"
bin=${V1:?pinned b12973 workspace}/build/bin
run() {
    local dest="$root/$1"
    shift
    bash scripts/isolated-run.sh "$dest" 2 1 30 taskset -c 0 uclampset -m 0 -M 340 "$@"
    awk '$2!=0 {exit 1}' "$dest/memory-events"
}
run build c++ -O2 -Wall -Werror -std=c++17 -I"$V1/llama.cpp/ggml/include" scripts/allocator-thp.cpp \
    -L"$bin" -Wl,-rpath,"$bin" -lggml-cpu -lggml-base -lggml -o "$root/allocator"
for mode in default 0 1; do
    flags=(-u GLIBC_TUNABLES)
    if [[ $mode != default ]]; then flags=("GLIBC_TUNABLES=glibc.malloc.hugetlb=$mode"); fi
    for kind in mmap posix repack; do
        run "thp-$mode-$kind" env "${flags[@]}" "$root/allocator" "$kind"
    done
done
run report python3 scripts/allocator_report.py mappings "$root"
cat "$root/report/out"
