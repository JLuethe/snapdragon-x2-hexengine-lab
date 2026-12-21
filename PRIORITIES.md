# Seven follow-up experiments · December 20, 2026

Selective Vulkan FP32 accumulation solved the observed short-prompt gate failure. Keep upstream CPU repacking and the current Inkling launcher. Wider deployment requires repeatable end-to-end gains.

| Goal | Evidence | Decision |
|---|---|---|
| Per-expert quantization | [Live Cascade dispatch](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/main/research/v3/MIXED.md) selected 134 expert projections. Reconstructing V3 through the new dispatcher reproduced its perplexity exactly at reported precision. | Implemented as a Q5_0 overlay. Perplexity worsened from 19.276 to 19.340 on the adaptive selection. Revisit ranking before compacting the file. |
| Beat CPU repacking | [SME tests](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/main/results/overnight/next-kernels.md) measured 164–174 tok/s on the paired path and 246–251 with repacking on cores 6–9. | Target missed. Avoid using microbenchmark gains to select a backend. |
| OpenCL fusion | Full 15-layer offload inside complete Llama inference. [Two histories](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/main/results/overnight/fused-model.csv) preserved the recorded prompt errors and had zero CPU continuation NMSE. | The first prompt sped up and the second slowed down. Keep the opt-in path. |
| Vulkan divergence | [279 observations](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/main/results/overnight/vk-trace.csv) localized substantial early error to projections. [FP32 accumulation](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/main/results/overnight/vk-acc.csv) on transformer matrix products lowered failing prompt NMSE from 0.001172 to 0.000386. | Both 64-ID prompts and one continuation each passed. No claim of general equivalence. Disabling flash attention only on GPU caused a KV layout error. |
| Inkling routing | [Eight-expert direct decode](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/main/TUNING.md) matched all compared logits. Four-thread Q4_K_M means improved 4.9% on prose and 8.1% on code. The separate Q4_0 experiment had mixed results. | The 12-thread follow-up stopped at 70.2°C. No retry. No production speed claim. |
| Memory and energy | [Hardware event counts](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/main/results/overnight/stream.csv) include user-space execution and child threads. | Physical DRAM bytes and total energy remain unavailable. The exposed PMU reports events. The battery sensor on external power measures battery flow. |
| Upstream fixes | At 04:03 UTC December 21, [llama.cpp #35252](https://github.com/ggml-org/llama.cpp/pull/35252), [#35275](https://github.com/ggml-org/llama.cpp/pull/35275) and [HexEngine #2](https://github.com/abdelkareemkobo/hexengine/pull/2) were still open. | No new actionable feedback. Wait for #35252 to merge before the authorized argsort submission. |

## Reproduction and limits

The [offline dashboard](results/history-x2.html) contains [155 series](results/history-x2.json). The results include short controls and partial diagnostics. Compare only matching protocols. The [workflow](https://github.com/JLuethe/snapdragon-x2-hexengine-lab/actions/runs/50725916655) checks patch contexts and downloads the public scalar results.

Build the optional event collector with cc -O2 scripts/bus-counter.c -o local/bus-counter under the guard. It opens the locally advertised armv8_pmuv3 bus_access event for the current process, excludes kernel and hypervisor events, and inherits across child threads. It does not change system permissions. A calibrated external meter is required for this laptop's whole-system energy. The dashboard accepts external samples as described in [the earlier report](X2-35-100.md).

All intensive runs were guarded. A separate preflight declined to start at 61.4°C. The peak of 70.2°C was sampled during the 12-thread stop. Remaining SSD space at review was about 21.0 GiB. Avoid allocating another full model. No kernel, firmware, system library or launcher changes.
