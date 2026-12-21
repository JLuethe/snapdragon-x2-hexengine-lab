#!/usr/bin/env bash
# Run guard and payload together in a short-lived service separate from the terminal.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if (( $# < 5 )); then echo 'usage: isolated-run.sh DIRECTORY RAM_GiB GROWTH_GiB TIMEOUT COMMAND ...' >&2;exit 2;fi
dest=$(realpath -m "$1")
ram=$2
growth=$3
seconds=$4
shift 4
[[ $ram =~ ^[0-9]+$ && $growth =~ ^[0-9]+$ && $seconds =~ ^[1-9][0-9]*$ ]]
(( ram >= 2 && ram <= 33 ))
awk -v needed="$((ram+6))" '/^MemAvailable:/ {ok=($2>=needed*1024*1024)} END{exit !ok}' /proc/meminfo
mkdir -m 700 "$dest"
git rev-parse HEAD >"$dest/revision"
printf '%q ' "$@" >"$dest/command"
date -u >"$dest/start"
unit="x2-case-$(date +%s)-$$"
echo "$unit" >"$dest/unit"
systemd-run --user --quiet --collect --wait --unit="$unit" --working-directory="$PWD" \
    -p MemoryAccounting=yes -p "MemoryHigh=$((ram-1))G" -p "MemoryMax=${ram}G" \
    -p MemorySwapMax=0 -p LimitCORE=0 -p KillMode=control-group -p "RuntimeMaxSec=$((seconds+15))" \
    -p "StandardOutput=file:$dest/out" -p "StandardError=file:$dest/log" \
    --setenv=OPENBLAS_NUM_THREADS=1 --setenv=OMP_NUM_THREADS=1 \
    bash -c '
        dest=$1; shift
        group="/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)"
        # Snapshot outside the sampling loop, including after a guarded stop.
        pressure_snapshot() {
            local name
            for name in memory.stat io.pressure; do
                if [[ -r "$group/$name" ]]; then
                    cat "$group/$name" >"$dest/$name.$1"
                fi
            done
            if [[ -r /proc/vmstat ]]; then
                grep -E "^(compact_(stall|success|fail)|allocstall_[a-z0-9_]+|thp_fault_(alloc|fallback)) " /proc/vmstat >"$dest/host.vmstat.$1" || true
            fi
        }
        pressure_snapshot before
        rc=0
        python3 "$@" || rc=$?
        pressure_snapshot after
        cat "$group/memory.peak" >"$dest/memory-peak"
        cat "$group/memory.events" >"$dest/memory-events"
        echo "$rc" >"$dest/exit.tmp"
        mv "$dest/exit.tmp" "$dest/exit"
        exit "$rc"
    ' case "$dest" "$here/guard.py" --monitor-memory --memory-history --stop-c 75 --growth-gib "$growth" \
    --output "$dest" --seconds "$seconds" -- "$@"
test "$(cat "$dest/exit")" = 0
