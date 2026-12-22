#!/bin/bash
set -euo pipefail
d=${1:?fresh directory}
mkdir "$d"
b=$V1/build/bin
run(){ bash scripts/isolated-run.sh "$d/$1" 2 1 50 taskset -c 6-9 uclampset -m 0 -M 340 "${@:2}"; }
flags=(-Wall -O3 -march=armv8.6-a+dotprod+i8mm+lse+rcpc+bf16 -Ilocal/second/host -Ilocal/second/include)
run prepare python3 scripts/stream-host.py "$d"
run quant clang "${flags[@]}" -c local/second/host/hex2_quant.c -o "$d/q.o"
for k in control hint chunk both;do
    run build-$k clang "${flags[@]}" scripts/stream-host.c "$d/$k.c" "$d/q.o" -L"$b" -Wl,-rpath,"$b" -lggml-cpu -lggml-base -pthread -lm -o "$d/$k"
done
for delay in 0 30;do
    for tag in a-control a-hint a-chunk a-both b-both b-chunk b-hint b-control;do
        k=${tag#*-}
        r=$tag-$delay
        run "$r" "$d/$k" "$delay" "$d/$r.bin"
        cmp "$d/a-control-0.bin" "$d/$r.bin"
    done
done
