#!/bin/bash
# Host-only instrumentation of a previously validated mailbox build.
set -euo pipefail
src=${1:?verified ring source}
dest=${2:?new directory}
mkdir "$dest"
cp -r "$src"/{host,dsp,include} "$dest/"
cd "$dest"
test "$(grep -Fc 'strcmp(dump_env,"0,1,0,1,0,1")' host/hex2_main.c)" = 1
test "$(grep -Fc 'printf("vtcm ' host/hex2_main.c)" = 1
sed -i 's/"0,1,0,1,0,1"/"44,45,44,45,44,45"/; /printf("vtcm /i\                printf("ticks %u %lu %u %llu\\n",i/2,pc,pf,(unsigned long long)qt);' host/hex2_main.c
bash host/build.sh
sha256sum "$PWD/host/hex2_main"
