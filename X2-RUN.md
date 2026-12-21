# X2 local inference and measurements

## December 21 UTC summary

Keep optimized CPU generation and Cascade V2a as defaults. Inkling routing preserved logits, but the gains were small on longer responses. Vulkan precision helped without clearing the accuracy gate. For HexEngine, the strongest lead is activation quantization. See the [task ledger](X2-120.md) for remaining work.

External power returned. Peak sampled workload temperature was 58.7°C. At the final storage check, 20.96 GiB remained free with the 8 GiB compressed swap device nearly full. Less than 1 GiB remained above the disk reserve. Large builds and full-model GPU comparisons are on hold. Long-context GPU tests still require supervision. No calibrated power trace was available.

## Local launcher

From this lab set H to this checkout, O to the OpenCL lab and V1 to the original b12973 Cascade checkout. M points to a local Llama 3.2 1B Q4_0 GGUF. Keep the sibling gguf-precision-lab checkout available for header inspection.

```sh
python3 scripts/inference.py "$M"
python3 scripts/inference.py "$M" --watch --seconds 10
python3 scripts/server-smoke.py "$M"
python3 scripts/inference.py "$M" --serve --seconds 120 --port 8181
```

The launcher ranks allowed CPU cores by Linux capacity and selects two or four workers based on architecture and temperature. Both phases stay on CPU pending broader accuracy validation. The thread policy is a heuristic. The bounded local llama-server exposes /v1/completions with alias x2 on loopback. Devices with unavailable power, invalid temperature, insufficient space or a failed launch stop. No automatic retry. The standalone watch command is for observation. The guard remains the authority for workloads.

A live loopback test returned four completion tokens from five input tokens and verified port closure. Peak 50.5°C. The meter importer passed synthetic integration and rejection tests. To import a time-aligned external USB-C meter trace, provide CSV columns seconds,volts,amps. Start at zero and stop exactly at the measured duration. Check that charging and battery discharge do not distort the measurement. Input power at the connector includes charging and conversion losses.

```sh
python3 scripts/meter.py trace.csv "$duration" "$generated" "$sha256" "$protocol" "$backend" --sync sync.json >external.json
export X2_EXTERNAL_METER="$PWD/external.json"
```

Run the [history generator](X2-35-100.md) with the variable set. No hardware meter trace was available.

## ARM counters

Run bash scripts/pmu-test.sh with a fresh label and model path. [Recorded counters](results/pmu-small.csv) cover the whole llama-bench process tree including initialization and warmup, build 59b7165 on cores 0–3, pp64 three repetitions at 169.29 tokens/s, peak 41.5°C. Counters include 58,783,269 L1D refills, 1,768,682 L2D refills and 59,041,970 backend memory stall events. L3D allocation read zero. Treat it as inconclusive. Enabled and running times matched. No dedicated memory controller appeared in Linux event sources. Bus accesses cannot establish physical DRAM bytes.

## Continuous checks

The scheduled compatibility job now scans llama.cpp interface markers for routed matrix dispatch, SME dispatch, suffix verification, Vulkan precision and state handoff, and the OpenCL graph. All markers were found on local 5ceda6d. The scan can detect removed names but cannot establish matching semantics or ABI compatibility. Patch context checks run separately.

## Cross-project checkpoints

- [Cascade V4](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/tree/bd310e5/research/v4) tested four individually helpful expert promotions. Combined held-out perplexity rose to 19.333 from V2b's 19.276. Keep V2a at 18.827. The histories are separate from calibration but have already been used to compare variants.
- [Qwen4](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/801408b/accelerators/MULTI.md) had no consistent positive timing window across four archived prompts. The partition screen estimates a CPU cost and includes DSP time in the join. Keep CPU execution.
- [OpenCL](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/83b7744/FANOUT.md) reused the packed gate input on 52 up projections across four passes, with identical reported errors to the control. QKV reuse remains open.
- [HexEngine short answers](results/score-by-task.csv) re-score the first 100 archived generations. CPU and DSP agree on 99 texts but both miss 20 answers. Most misses are span extraction, logic and unit conversion. The score uses normalized exact answers. The diagnostic base already matched upstream 9ce915e when checked.

## Repeatability, speed and precision

- [Fresh DSP sessions](results/repeat.csv) reproduced 100/100 prior token sequences, 80/100 normalized correct answers and 99/100 text matches against the archived CPU. These are the same 100 prompts. Run scripts/repeat-answers.sh one batch at a time with the pinned listener candidate and use scripts/repeat-report.py. All ten shutdown journals passed the classifier. Peak 52.9°C. The extracted FastRPC listener fixture also passed 10,000 sequential and 2,000 two-thread cycles across two simulated domains. It does not cover all concurrent application lifecycles.
- [Inkling routing](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/1345aeb/benchmarks/ROUTING.md) changed zero logits in 50 short prompt pairs and one story tested at both 128 and 512 steps. Story gains were 2.7% and 2.8%. Dynamic routing across two CPU clusters regressed.
- [Vulkan](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/71ed493/VULKAN-PRECISION.md) increased two-step numerical passes from 47 to 81 per 100 with FP32 accumulation requests on 16 blocks. Only three of six 12-token continuations were identical. On the 64-token seed, the first block alone passed. Omitting block 5 hurt most.
- [Cascade routing](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/tree/7b2b5c1/research/v4) predicted a requested expert at the next token in 2,992/8,809 cases. Full-expert prefetch remains unjustified.
- [FastRPC](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/1881e08/accelerators/MULTI.md) took a median 62.892 µs across 50 read-only hardware queries independent of inference.
- [SME](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/eb31f43/SME-BANK.md) retained weights across calls and measured roughly 95 ns streaming setup and ZA clear overhead. Variability precludes a deployment decision.

The [history view](results/history-x2.html) tracks 165 series including V4 and fused OpenCL. Direct measurements and historical controls have distinct scopes. The [checklist](X2-120.md) keeps pending tasks open.

## Upstream review

At 05:17 UTC on December 21, [llama.cpp #35252](https://github.com/ggml-org/llama.cpp/pull/35252) was open with one approval, 12 passing checks and a request for another review. The approved argsort follow-up remains conditional on merge. [HexEngine #2](https://github.com/abdelkareemkobo/hexengine/pull/2) was open without feedback. No additional submission.

## Subsequent checks

- [Warm routing and PMU counts](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/6dd169a/benchmarks/ROUTING.md) show changes from −0.27% to +0.85% across the two formats and prompts. Large cold-control ratios do not repeat. Whole-process bus events were lower on the Q4_0 expert model. CPU cluster placement matters.
- [Suffix verification](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/5d3901e/benchmarks/SPECULATION.md) matched ordinary greedy tokens in eight comparisons without snapshots. Adaptive depth was 18.8% faster on repetitive text and much slower elsewhere. Enabling recurrent snapshots produced a coding mismatch at token 55. Reject this variant.
- [SME K-block arithmetic](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/080d3fa/SME-K.md) matched the ARM Q4_K and IQ4_XS vector-dot reference in 24,576 outputs. The Qwen2.5 model achieved 53.15 prompt tokens/s versus 44.97 without repacking and 76.02 with upstream repacking.
- The minimum seed mask for Vulkan passed only 51/100 broader checks. Keep the CPU accuracy control.

## Blockers and boundaries

The available storage margin above the 20 GiB reserve is around 1 GiB. Preserve existing models and volatile weights. Full-size alternate checkpoints, large GPU placements and model downloads need a separate resource plan. Known unstable long-context GPU attention and kernel changes remain supervised. No firmware, kernel or power-profile changes were made. Real energy rankings require verified external meter readings. The remaining scheduler and speculative backend integrations need correct, faster candidates first.

## Launcher and follow-up results

Use python3 scripts/inference.py "$M" --dashboard for a live terminal view over SSH. Redirecting it prints one snapshot. An optional --fallback-server may point at another trusted local CPU server. It is used only if the primary executable is missing or inaccessible. An integration test provided a missing primary and served four completion tokens from the configured alternative, peak 48.4°C. Runtime failures terminate the group.

[Native n-grams](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/b6506a3/benchmarks/SPECULATION.md) matched all four controls. Total request time changed by only about 0.02 seconds in 31.4 seconds. The [Qwen4 buffer audit](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/cb0e11f/accelerators/MULTI.md) found no supported host-pointer import path for the existing mapping, leaving 16.25 MiB of logical copies in a 40-block pass.

[Q8_0 OpenCL](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/2b236a9/candidates/README.md) matched all 9,648 oracle values on the X2. [Vulkan projection selection](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/2b236a9/VULKAN-PRECISION.md) passed both errors on 67/100 attention-only and 69/100 feed-forward-only trials. Eight patch context checks passed locally against llama.cpp 5ceda6d, FastRPC cee3789 and HexEngine 9ce915e.

## Repeated CPU trials

The [short screen](results/cpu-policy.csv) reversed the order of two and four workers pinned from core 6 and uclamp maximum 250, 340 and 420. Each row records the median of three b12973 llama-bench samples with upstream repacking, Llama 3.2 1B Q4_0. Four workers at 420 led both passes. Peak 45.1°C across the screen. The cap is a scheduler input and does not directly set CPU frequency.

[Longer runs](results/sustained.csv) used 48 repetitions per workload, four performance cores. Each cell gives first, middle and last medians of 16 observations. Run scripts/cpu-policy.sh then scripts/cpu-policy-report.py, and scripts/sustained.sh then scripts/sustained-report.py in the original lab environment.

| Cap | pp128 tokens/s | tg32 tokens/s | Elapsed | Peak |
|---|---|---|---:|---:|
|340|203.87 / 204.23 / 203.91|62.11 / 62.13 / 62.14|55.84 s|40.3°C|
|420|255.20 / 256.11 / 255.66|71.38 / 71.42 / 71.50|46.43 s|43.4°C|

Use four workers at 420 for this short 1B benchmark. The general server keeps 340 because different models and long requests have separate thermal behavior. A minute of measurements cannot establish a long-term thermal ceiling or efficiency optimum.

The [general CPU routing candidate](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/60abbec/benchmarks/ROUTING.md) passed 896 instrumented operator comparisons across four formats. Keep it experimental until performance reproduces. The highest sampled workload temperature in this group of experiments was 58.7°C during the OpenCL test. Approximately 21.0 GiB remained free.

## Follow-up experiments and decisions

- [Inkling on mixed cores](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/c28dfd2/benchmarks/ROUTING.md) used pinned workers after an unpinned trial was stopped for unreliable placement. Weighting work by CPU capacity beat an equal split by 9.91% over 16 steps. Over 128 steps the generic, equal and weighted controls averaged 8.125, 7.481 and 8.175 tokens/s with identical logits. The 0.61% advantage over generic routing is too small to adopt. Predictive hints for 1, 4 and 16 cache lines produced no clear gain.
- [Cascade fixed-route comparison](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/tree/399b1c6/research/v4) covered 134 candidates across four histories. V2a reduced output squared error by 13.99% on up and 5.79% on down relative to V2b, even as down weight error increased 17.4%. This supports testing activation-based selection. The experiment cannot attribute the entire perplexity difference to these experts.
- [Qwen4](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/cb0e11f/accelerators/MULTI.md) stages 16.25 MiB of logical copies per pass. The pinned HTP backend lacks host pointer import. The query latency above excludes unfinished DSP work and copies, so it cannot explain the entire observed wait.
- [Block 26 replay](results/block26.md) isolated six recorded inputs. Activation quantization alone changed the residual by median L2 576.51, versus 22.99 for rounding both accumulation stages every 32 products. Simulated FP16 cache storage improved all 12 key/value vectors at 512 versus 272 bytes per row. Validate activation precision first on device.
- [OpenCL event chaining](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/78ef048/LAYOUT.md) cut host elapsed time 60–66% on an integer dot microbenchmark. Measure graph-level gains with all host reads and buffer lifetime dependencies preserved before changing dispatch.
- [Matched projections](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/5ac8d3c/VULKAN-PRECISION.md) used real Qwen4 and Cascade weights with seeded activations. Vulkan FP32 requests reduced error in all eight batched cases. At 64 columns Cascade's state-space output took 1.28 ms on Vulkan FP32, 2.50 ms on OpenCL and 9.98 ms on two CPU cores. The CPU led both single-column Qwen4 cases. Transfers were excluded.

## Compatibility checkpoint

All 24 local Python tests passed, including forward, reversed and drifted patches in an extracted source tree nested inside a checkout. The checker now prevents Git from silently skipping paths relative to an outer repository. The storage guard test supplies projected bytes directly to fit the test wrapper's file cap.

Source markers, six OpenCL patches and the Inkling routing patch passed against llama.cpp 6a72ead8115d17ffe8d37bd32d49cd1135548f96. FastRPC and HexEngine checks used the pinned revisions above. These checks cover source context only. The [subgroup draft](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/ac8d764/candidates/subgroup-review.md) and [Vulkan reproducer](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/ac8d764/candidates/precision-review.md) are ready for local review. Neither was submitted.

The meter importer now requires a synchronization sidecar. Supply the calibration receipt identifier in calibration, the nominal sample interval in period_s, and matching arrays host_seconds (monotonic elapsed time) and battery_state (Linux power supply status). Keep the actual calibration record locally. The importer checks the supplied metadata and cannot authenticate calibration. It rejects active charge/discharge, changing status, gaps above 1.5 periods and disagreement above the smaller of 20 ms and 10% of the sample interval. The history importer repeats these checks on external JSON. Legacy traces without this evidence cannot enter energy rankings.
