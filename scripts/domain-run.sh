#!/bin/bash
set -euo pipefail
root=$(realpath "${1:?results directory}")
group=$2
backend=$3
[[ $group =~ ^[0-9]$ ]]
args=()
case $backend in
    cpu) suffix=-cpu; args=(cpu);;
    dsp) suffix=;;
    *) exit 2;;
esac
case_dir=$root/answers$suffix-domain/$group
dest=$root/$backend-$group
test ! -e "$case_dir"
if ((group));then test -f "${case_dir%/*}/$((group-1))/verified";fi
start=$(date +%s)
rc=0
bash scripts/isolated-run.sh "$dest" 5 1 60 uclampset -m 0 -M 340 env X2_SHELL_DIR="$CDSP_DIR" X2_RESULTS="$root" X2_KEY_SUITE=domain \
    LAB_LIB="${LAB_LIB:?}" RPC="${RPC_DIR:?}" RAYON_NUM_THREADS=1 OPENBLAS_CORETYPE=ARMV8 \
    ADSP_LIBRARY_PATH="$PWD/local/two/dsp/out;${CDSP_DIR:?}" local/py/bin/python scripts/answer-key.py "$group" "${args[@]}" || rc=$?
tail -3 "$dest/log"
if [[ $backend == dsp ]];then
    test -s "$case_dir/pid"
    sleep 1
    journalctl --user --since "@$start" _PID="$(cat "$case_dir/pid")" --no-pager -o short-precise > "$case_dir/journal"
    grep -q 'CDSP session rc=0x0' "$dest/log"
    PYTHONPATH=scripts python3 -c 'from shutdown import classify;import sys;sys.exit(classify(open(sys.argv[1]).read())!="no_error_seen")' "$case_dir/journal"
fi
test "$rc" = 0
PYTHONPATH=scripts python3 -c 'from supervised_report import counters;import sys,pathlib;print(counters(pathlib.Path(sys.argv[1])))' "$dest"
cat "$dest/out"
touch "$case_dir/verified"
