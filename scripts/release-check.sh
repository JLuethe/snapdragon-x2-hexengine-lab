#!/bin/bash
set -euo pipefail
d=${1:?fresh absolute directory}
mkdir "$d"
run(){ bash scripts/isolated-run.sh "$d/$1" 2 1 60 taskset -c 0 uclampset -m 0 -M 340 "${@:2}"; }
run build c++ -O2 -Wall -Werror scripts/release-test.cpp -o "$d/test"
run readback "$d/test"
run compile python3 scripts/build-release.py "$V1" "$d"
run rssbuild c++ -O2 -Wall -Werror scripts/release-rss.cpp -o "$d/rss"
run rsscheck "$d/rss"
