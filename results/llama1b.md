# Llama 3.2 1B Instruct Q4_0 on the Zenbook A16

On 20 December 2026 the A16 reached **5,155.5 prompt tokens/s** on HexEngine. That is within one token/s of [Kobo's published result](https://github.com/abdelkareemkobo/hexengine/tree/9ce915e13ab374f32b5641eaa917db656f88ef1c). This is a local comparison. We used our own prompt IDs, Balanced power and the SSD-test kernel. Kobo reports the performance profile. We could not verify that the model hashes and inputs were identical.

| Measurement | Samples in tokens/s | Highest sampled temperature |
|---|---|---:|
| HexEngine pp512, one warm-up | 5153.5, 5141.6, 5171.3 | 51.9°C |
| HexEngine 64 decode steps after a 64-token prompt, separate processes | 257.3, 260.7, 261.2 | 56.6°C |
| llama-bench CPU pp512 | 923.953, 922.89, 925.32 | 73.3°C |
| llama-bench CPU tg64 | 174.118, 174.364, 175.0 | 73.3°C |
| Tuned CPU pp512, two three-run means | 1994.15, 1985.21 | 78.4°C |
| Tuned CPU tg64, two three-run means | 170.72, 175.02 | 78.4°C |

The CPU benchmark used synthetic inputs and tg64 at zero depth. These measurements do not support a paired speedup estimate. The tuned CPU used the OpenCL lab's ops CPU library via LD_PRELOAD. CPU runs used 12 threads on cores 6–17 with flash attention and no GPU offload. The HexEngine numbers exclude startup and model preparation.

## Accuracy

HexEngine's own 64-token prefill versus one-token-at-a-time test found 64/64 matching INT8-head winners and worst hidden-state cosine 0.9990647. Comparing those same HMX prefill positions to llama.cpp CPU gave **62/64** matching winners. The CPU winner was among the top five in all 64 rows. The two changes came at zero-based positions 48 and 57, with CPU top-two gaps of 0.00948 and 0.07165. Both were among eight rows with gaps below 0.1. See [full comparison](llama64.json). This test uses the full INT8 output projection, while the timing runs used sketch selection. It does not establish equivalence on free generation or longer documents.

## Reproduction details

- Host kernel 7.3.8-25-omarchy-ssdtest, Clang 23.1.5, Hexagon tools 21.0.04, native Make and QEMU for the SDK tools.
- GGUF SHA-256 `fa0390e7c043f89ae1847bd6682d748041a99d4ef3de0e0b27d33b6af97a8be8`. The 16-layer image used 524 MiB of tiles and 752 MiB of vocabulary data.
- HexEngine 9ce915e with [unmap before close](../patches/unmap-before-close.patch), Q8_0 KV, context 4096, CPU fraction 0.20, 1536 of 8192 FFN neurons per layer on CPU for decode. The DSP mapped all FFN weights for prefill. CDSP reported 8 MiB VTCM and HMX steps up to 64.
- The OpenCL lab's study.py generated the 64-token document and 512-token code prompts from llama.cpp 5ceda6dfc410503d493fb303e9ddb72e0b4ef6f5. SHA-256 for space-separated IDs ending in a newline was `7337b8430005ef5e795aea62c1af73c8c43331a6c8157832bf4363c317f72dd7` and `654db23f1e627a054579768c744c8747e08d1963e1b768f150d2138b13ed84af` respectively.
- For accuracy only, apply [capture.patch](../patches/capture.patch) to a separate host build. Set HEX2_PF_CHECK=64, HEX2_PROMPT_IDS to the document IDs and HEX2_LAB_CAPTURE to a new local output path. Build [reference.cpp](../scripts/reference.cpp) against the CPU-only llama.cpp libraries at the revision above and pass GGUF, IDs and output file. Run `python scripts/compare.py cpu.bin hex.bin --vocab 128256` with NumPy.

## FastRPC findings

The distro library failed to locate the OEM unsigned shell even with ADSP_LIBRARY_PATH set. The [existing Qwen4 FastRPC setup](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/main/accelerators/BRINGUP.md) worked when selected through process-local LD_LIBRARY_PATH. No system firmware change was needed.

With the original host, closing the final handle deinitialized the domain before five unmaps, which each logged 0x6b. Moving close after those unmaps eliminated those errors on the same two-token smoke input and produced the same text. A separate listener exit message (0x8000040d) still appears at teardown. The process returned success. This remains a candidate patch pending broader testing.
