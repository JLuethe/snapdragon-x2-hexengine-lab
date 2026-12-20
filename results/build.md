# Rebuilding HexEngine on ARM Linux

The clean second checkout at 9ce915e built with [build.sh](../scripts/build.sh) in 35.22 seconds including the sampler. Peak sampled temperature was 65.5°C. The first checkout had two failed CMake configurations in separate directories before the successful Make build. No upstream tracked source changed for either baseline.

| Output | SHA-256 after path normalization | ELF build ID |
|---|---|---|
| AArch64 host | 9bef4a7b7c7a9fa306299c85227e0b50d6d47f56f6aeb9f72f97b179ee3089a7 | 57ce2691d3f1a1fc022cfae36aa57db641103ea7 |
| AArch64 sampler | 8d94c361abe540c3556b049dbceba61e47854b89baed8aaa0a58cee6d6431deb | 85e302b702fb0f1c903cddd4d13a7b615d685350 |
| Hexagon DSP | 52df89152c78fab50d0902fa7853c9057cbb71a4169df3091a3c0cc166c8a0ad | 351b0ac7d4d67aa5 |

The initial host IDs were 3c0d0ffb25bbc9b4b0513f6c0c3bd05e9291da7b and 9789677ff0038a3e1d9c020679610223797c59b9. The generated RPC stub embedded its absolute source path. Mapping the checkout root to a dot with Clang's -ffile-prefix-map made both builds byte-identical at the same FastRPC prefix. Changing the linked runtime path may still change the binary. The DSP and sampler were already identical.

The SDK came from the existing QVAC setup (6.7.0.1 with tools 21.0.04). Both labs use the same QEMU sysroot, patched runtime and OEM shell. HexEngine built against the distro FastRPC headers and SDK stddef directory, then loaded the QVAC runtime. The distro runtime alone failed shell discovery. The upstream example uses an SDK directory named 6.7.0.0.

[inspect.sh](../scripts/inspect.sh) takes two checkout roots and one or more GGUF files. It reads ELF metadata and saves dynamic imports in local/. The host has 82 imported symbols with direct dependencies on libcdsprpc.so.1, libm, libgcc_s, libc and the AArch64 loader. The DSP has 51 with libc and libgcc. The CPU sampler has 33. These are dynamic imports, not a count of loader failures. GNU readelf warned about a nonstandard DSP note but recovered the build ID.

The standalone metadata check linked no FastRPC code. It found 147 tensors and 128256 tokens for Llama, 339 and 151936 for Qwen2.5, and 399 and 151936 for Qwen3. All three directories used 32-byte alignment. This checks directory offsets and tensor lookup, not numerical content.
