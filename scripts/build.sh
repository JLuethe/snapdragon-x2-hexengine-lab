#!/usr/bin/env bash
set -euo pipefail
export CC="$(realpath "$(dirname "$0")/host-cc.sh")"
cd "${1:?pass a clean HexEngine checkout}"
test "$(git rev-parse HEAD)" = 9ce915e13ab374f32b5641eaa917db656f88ef1c
: "${FASTRPC_DIR:?set FastRPC install prefix}"
export FASTRPC_DIR
: "${HEXAGON_SDK_ROOT:?set SDK path}"
sdk=$HEXAGON_SDK_ROOT
cmake -S dsp -B dsp/lab -G "Unix Makefiles" -DCMAKE_TOOLCHAIN_FILE="$sdk/build/cmake/hexagon_toolchain.cmake" \
 -DHEXAGON_SDK_ROOT="$sdk" -DHEXAGON_TOOLS_ROOT="$sdk/tools/HEXAGON_Tools/21.0.04" \
 -DDSP_VERSION=v81 -DPREBUILT_LIB_DIR=toolv21_v81 -DCMAKE_BUILD_TYPE=Release \
 -DCMAKE_INSTALL_PREFIX="$PWD/dsp/out" -DCMAKE_INSTALL_LIBDIR="$PWD/dsp/out"
cmake --build dsp/lab -j1
cmake --install dsp/lab
bash host/build.sh
clang -O3 -Wall -Werror -march=armv8.6-a+dotprod+i8mm+lse+rcpc+bf16 \
 host/test_sampler.c host/hex2_sampler.c host/hex2_sme_lmhead.c -pthread -lm -o host/test_sampler
