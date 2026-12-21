# Snapdragon X2 · December 21 morning report

## Interruption and recovery

At 21:53 Pacific on December 20 the Linux memory-pressure manager terminated the terminal group while loading Inkling. The incomplete capture has no final temperature or exit code. The session could not check PRs or run benchmarks while disconnected. Work resumed at 07:23 Pacific on December 21. Both [llama.cpp #35252](https://github.com/ggml-org/llama.cpp/pull/35252) and [HexEngine #2](https://github.com/abdelkareemkobo/hexengine/pull/2) were open at the first checks at 05:49 and 15:23 UTC. The former had one approval. Argsort remains conditional on merge.

The [isolated runner](ISOLATION.md) passed 25 Python tests and a separate systemd scope check. New traces used a fresh comparison conversation and service memory ceilings. No automatic retry of the interrupted case. A later command-line fixture mistakenly started a real loopback server during an Inkling run. It was terminated during loading after 15 seconds. The port closed and that timing series was discarded. An isolated fixture with a dummy executable verified both the V2a override and baseline default without invoking a model.

## Results and reproducibility

- [Model selection](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/1ad6b9a/CASCADE-SELECTION.md) identified the V2a expert type in five scripts. Checks used an explicit path. The removed Q4_K_M and BF16 copies remain absent.
- A CPU-only V2a run on cores 0 and 1 reproduced the four archived negative log-likelihood sums over 383 predictions and all four displayed answers. The archive contains only the first displayed line of each response. Full historical token equality remains unverified. The peak was 53.2°C.
- [Route predictions](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/49b4eea/benchmarks/REUSE.md) used new traces across three models. Coverage and precision move in opposite directions. None of the predictions justify copying full expert weights.
- [Activation precision](results/activation-choice.md) separates gate, up and down input quantization across 102 CPU replays. Test higher precision on the shared gate and up input first. The recorded hidden states do not identify a first layer changing the vocabulary winner.

## Run manifest

The growth column gives the additional disk budget passed to the guard, including scratch. Each run requires the 20 GiB reserve in addition to its budget.

| Case | Required local artifacts | Mode | Growth GiB |
|---|---|---|---:|
| Cascade validation | V2a receipt and model, four fixed passages, b12973 eval | CPU | 2 |
| Routing capture | b12973 CPU capture, conversation 1, 4 or 7 and one retained model | CPU | 1 |
| Distance sweep | Inkling Q4_K_M, weighted CPU module, pinned checker | CPU | 1 |
| Activation replay | Qwen2.5 source GGUF, compiled helper and six input traces | CPU | 2 |
| KV estimates | Recorded per-plane metrics | Offline | 1 |
| Qwen4 event probe | Q4_K_XL, private split module, matching HTP host and RPC | Device after fixtures | 1 |
| Mixed precision rebuild | Deleted BF16 or downloaded source weights | Excluded | — |
| Unstable attention | Supervision required | Excluded | — |

## 07:48 Pacific checkpoint

- [Inkling](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/111a33e/benchmarks/REUSE.md) matched all logits over 128 generated tokens. Weighted routing reached 8.196 vs 8.134 tokens/s generic (+0.76%). Adding hints gave 8.187. Two timed repetitions per mode on one story justify further tests only.
- [Qwen4](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/ff9c173/accelerators/THREAD-DRIFT.md) matched just one of four short optimized CPU continuations on the four-layer split. The split added a median 9.36 ms. Changing CPU prefill threads reproduced two changed continuations separately. Both contexts in the split comparison requested six threads, so the cause remains open. A private single-row Q8_0 control on recurrent gate projections restored exact CPU score agreement in 40/40 arrays vs 0/40 across thread settings. Median prefill cost change was +0.825 ms (−0.499 to +5.617 ms). Recheck all three differences with matched CPU dispatch before extending the split.
- [HexEngine first disagreements](results/branch-ranks.csv) use the same saved prefix for CPU and device and both full vocabulary distributions. In eight of ten cases the winners traded first and second place. In the museum case the device winner ranked third on CPU and the CPU winner fifth on device. Median top-100 overlap was 95, median total variation 0.0621. These are replays. The quantizer passed zero, tie and ±1,040,384 fixtures.
- Earlier [SME panel](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/3cece82/SME-K.md) passed 6,802 additional reference comparisons. The isolated Qwen2.5 configuration lost 30.59% on pp128 and 25.60% on tg8 against repacking in four alternating pairs. Keep upstream defaults.
- [Rusticl event chaining](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/3cece82/results/dot-events-repeat.csv) matched the integer reference on all 28 batches. The packed twelve-command median fell from 1.975 to 0.608 ms over six rounds. This measures a short microbenchmark. Rusticl still warns about libclc. No resident attention experiment was attempted.
- Last PR check at 15:47 UTC showed both requests still open with no review changes. The highest recorded temperature across the session was 67.4°C. After recovery the discarded overlap reached 62.5°C and clean runs reached 57.9°C. The last storage check reported 143.4 GiB available.

## 07:54 Pacific checkpoint

[Current OpenCL source checks](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/20c74e2/submissions/README.md) used six upstream files pinned at 58b4833a after a 90-second shallow fetch timeout. All candidates applied. The GPU compiler reproduced both argsort errors and accepted the fix. Q4 and Q8 each matched 9,648 outputs. The MoE and workgroup checks compiled extracted logic with CPU assertions and a mock enqueue. The nested-source regression test also detected deliberate drift. The reviewer requested a second acknowledgment. Wait for it and merge before submitting argsort.

[The offline registry](results/registry.csv) ranks only the archived exact 512-input, 65-output fixtures. Run scripts/registry.py with the OpenCL lab results/x2/league.csv as argument. It estimates warm time from median first-token latency and throughput for 64 further tokens. It excludes startup. The fastest matching fixture used the HexEngine sketch on both models. Independent generation diverged on other prompts. No recommendation transfers to another prompt or backend revision. Mixed routes require measured handoff time and end-to-end agreement. No such route was eligible. The live launcher remains CPU-only.

The selector permits an independently validated CPU alternative only during configuration preflight. Tests cover missing libraries, unsupported configurations, stale CPU revisions and power loss during fallback. The 28 platform and safety tests passed. No calibrated meter trace exists. Energy cells remain blank and meter validation used synthetic inputs. See [meter requirements](X2-RUN.md).

## Morning closeout · December 21, 2026

[Overnight checklist](OVERNIGHT-120.md) and [parent objectives](X2-120.md) track different scopes. After the supervised follow-up, 116 of 120 overnight items have evidence at the requested scope and 4 remain open. See the [five-task tracker](ACCELERATION.md). Checked items include negative results, offline analyses and simulations explicitly requested in the plan. No inference default changed.

### Additional measurements

- [Hexagon](results/dec21-device.md) restored all four A vectors exactly after changing the first token to B. FastRPC error 107 during close ended hardware work despite process exit zero. This supersedes the earlier clean initialization check. No retry. Offline, the control's first projected winner change appeared at block 26. The best replay by winner count still disagreed at 50 of 1,344 positions. Use CPU for correctness.
- [Qwen4](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/3918c7d/accelerators/MULTI.md) staged 1.625 MiB across four layers. Both held-out cases failed continuation agreement. The latency replay rejected the split. No host import or real overlapping expert execution was demonstrated.
- [Vulkan](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/2c52f09/VULKAN-PRECISION.md) passed the strict precision gate on just one of four held-out prompts with blocks 3, 5 and 13. Reject this mask. For the V2a SSM projection at width 64 including transfers with resident weights, Vulkan took 1.28–1.34 ms, OpenCL 3.16–9.73 ms and CPU 10.08–10.10 ms. Vulkan also had higher NMSE than OpenCL (0.000101 versus 0.0000142). These are two run medians per backend on one matrix.
- [OpenCL](https://github.com/JLuethe/snapdragon-x2-opencl-lab/commit/b99e823) matched the synchronous control at widths 1, 16 and 64 with a Q8 upload event. Discarded an initial trace with two backend libraries loaded. A single-module 15-layer, 64-ID probe without GPU attention recorded 168 projection rows across 56 groups. K and V crossed a graph boundary from Q despite the shared address. Keep separate packed buffers. Prompt NMSE was 0.000151 and next-step NMSE zero. No model speedup claimed.
- Earlier [SME panel](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/b9797ba/SME-K.md) lost to repacking in all 20 shape comparisons including eight held out. The isolated opt-in panel remains experimental.
- [Short Llama 1B CPU runs](results/short-cpu.csv) used forward and reverse orders, eight samples per process and two processes per setting. With four workers, increasing the utilization cap from 340 to 420 moved pp128 from 204.13 to 255.54 tokens/s and tg32 from 62.16 to 71.51. At 420 the two process medians spanned 255.23–255.86 and 71.38–71.64 respectively. Two workers at 420 gave 128.20 and 40.98. Peak 56.7°C. Longer steady-state limits and joules per token remain unknown.
- [Inkling](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/3de1c4d/benchmarks/SPECULATION.md) scheduling and acceptance simulations do not establish device gains. A supplementary hint validation stopped on memory pressure at 10.59% and 43.2°C with zero cgroup OOM kills. Its new bounds checks compiled but full inference remains unvalidated. The [rollback control](results/draft-gates.md) verified discarded-token independence in six Qwen2.5 trials. Changing batch shape still changed logits.

### Outstanding overnight items and next experiments

| Items | Missing evidence and next step |
|---|---|
| N013 | Neither historical V2a log stored full generated IDs. The new evaluator can capture them for future comparisons. |
| N076 | Direct and fallback SPIR-V variants audited. Capture the selected shader key per projection to verify live selection. |
| N077 | Original Q4_K_M tensor types recovered. V2a matched V2b for both sampled matrices. Actual Q4_K_M pipeline identities and numerical outputs remain unavailable. |
| N114 | Argsort remains gated on #35252 merging and contribution conditions. |

The older extended checklist still lacks the original event timestamps for I02. No calibrated power samples, replacement weights or previously unstable GPU runs were used. Local case directories retain raw outputs and logs. Published files contain summaries and numeric samples. At this checkpoint storage was 143.4 GiB free. The highest recorded sample remains 67.4°C with the interruption gap described above.

### GitHub

The active checks at 15:23, 15:47, 16:11 and 16:19 UTC found #35252 open with one approval and a second review requested. HexEngine #2 remained open without comments or reviews. No new upstream PR or external response was sent. Reviewed work is published in this lab, the linked OpenCL, Qwen4 and Inkling repositories, [GGUF Precision Lab](https://github.com/JLuethe/gguf-precision-lab/commit/c45b9bd) and [Cascade](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/commit/399b1c6). Unrelated Qwen4 edits stayed local.

## Follow-up after the device stop

The [narrow FastRPC candidate](patches/listener-deinit.md) built from clean source. A mocked two-thread listener test reproduced error 107 in 2,762 baseline shutdown-first cases and eliminated it in 2,689 candidate shutdown-first cases. Injected bad-state and retry failures retained their codes. No device retest or system library change. The hardware gate remains closed.

[Three private diagnostic builds](results/trace-preflight.md) passed import checks. The pre-existing block 26 prefill normalization traces agreed with the CPU reference rounded to FP16 on 4,608 of 4,608 values. The selective and matched-input experiments still require supervised hardware measurements. No device was opened. Storage after these builds was 143.3 GiB free.

### 08:34 Pacific checkpoint

The [Inkling depth harness](https://github.com/JLuethe/a16-inkling-2-mini-base/commit/e15c26d) linked with separate draft, verifier and recovery timers. The cost calculation passed a synthetic example and five rejection checks. The [Vulkan diagnostic](https://github.com/JLuethe/snapdragon-x2-opencl-lab/commit/90e4e22) linked both dispatch markers. Its report paired 24 synthetic markers and rejected six malformed sets. These tools still need guarded measurements. The highest observed sample in this follow-up was 53.2°C during compilation. No additional overnight boxes closed. Both upstream requests were unchanged at 16:22 and 16:34 UTC.

## 08:43 Pacific follow-up · 111 of 120

- N071 [ranked 277 failed Vulkan steps](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/930dc0e/VULKAN-PRECISION.md) by winner change, CPU gap and error with the requested layers and projection family. CPU-only reconstruction reproduced all eight previously recorded control gaps. Across six main policies, 28 of 32 changed winners passed that step's NMSE threshold. All flips occurred below a CPU top-two gap of 0.25. This retrospective finding cannot certify a deployment threshold.
- N087 [measured draft and verification phases](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/6e9953e/benchmarks/SPECULATION.md) on a Llama 3.2 1B Q4_0 CPU control. On one repetition prompt, depth one already won. Depth five gave 1.569× median decode throughput (1.565–1.577× across four paired trials) and all 24 speculative sequences matched. The separate Inkling estimate suggests depth two on repetition from two historical schedules and new vocabulary-only proposal measurements. No full Inkling load was attempted. The 1B width effects caution against extrapolating a linear fit.
- Reasoning failed in a separate mixed smoke test at depth one. The harness aborted and the run was excluded from speed claims. A teacher-forced CPU diagnostic isolated the first winner change at token 24. Changing the rejected ID left the mismatch intact. Recomputing the committed row after rejection restored all four 64-token independent sequences in one CPU check. Prose slowed down. Keep serial decoding as default.
- Peak 50.9°C for these new CPU checks, 143.3 GiB free. Both PRs remained open at 16:43 UTC. GPU and DSP testing stayed stopped.

## 08:55 Pacific follow-up · 112 of 120

N059 passed with an [opt-in SME kernel using upstream repacked weights](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/0548f36/SME-REPACK.md). Batching eight integer products together and keeping the scale and minimum reductions separate preserved the reference results. All 20 graph shapes and 40 additional boundary and fallback cases matched. Across two CPU configurations, all 48 Qwen2.5 logit vectors matched byte for byte on control, prose and code inputs.

Four alternating pairs per group measured Qwen2.5 1.5B Q4_K_M with FP16 KV, four threads, 128 prompt tokens and eight decode tokens. Changes below are medians of paired ratios.

| Cores | Utilization cap | Stock prompt tok/s | SME prompt tok/s | Prompt change and range | Decode change |
|---|---:|---:|---:|---:|---:|
| 6–9 | 340 | 87.94 | 99.66 | +13.33% (+10.59% to +14.46%) | −0.11% |
| 0–3 | 380 | 76.13 | 102.39 | +34.49% (−8.60% to +35.68%) | −0.22% |

The first 0–3 pair regressed in both phases for an unknown reason. Keep the default unchanged pending another compatible model and longer trials. Peak for this series was 52.3°C. Recorded overnight maximum remains 67.4°C with the capture gap above. Free storage was 143.2 GiB. No further accelerator jobs ran. At 16:54 UTC #35252 remained open with one approval and HexEngine #2 remained open without a review.

## 08:57 Pacific follow-up · Qwen4 accuracy

[First divergent tokens](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/ff9c173/accelerators/THREAD-DRIFT.md) were all second choices under CPU replay, with gaps of 0.112, 0.252 and 1.075 logits. Investigate prompt 3 first. The two-thread control did not reproduce this change. The paired score capture host compiled and the analysis passed a saved CPU pair and rejected corrupt data. Peak for the follow-up was 43.2°C. N098 remains gated on supervised device diagnosis and a passing accuracy comparison.

## 08:59 Pacific follow-up · FastRPC

The [listener loop test](patches/listener-deinit.md#full-listener-loop-and-exit-notification) verified real Linux exit notifications with simulated DSP replies. Each build signaled 1,200 times. The candidate removed all 400 teardown verification errors while preserving 200 missing-session errors, 200 bad-state errors and 200 failed retries. Peak 40.9°C for the final fixture. The earlier five-case fixture peaked at 43.6°C. Device supervision is still required. No installed libraries changed.

## 09:02 Pacific follow-up · Cascade dispatch

[Recovered conversion metadata](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/58487cf/VULKAN-PRECISION.md#cascade-q4_k_m-conversion-evidence) matched V2a on all 401 shapes. Formats changed for 150 tensors. Both audited projections changed to Q8_0 from Q4_K and Q5_0 respectively. Among the 22 offline shader variants, Q4_K floating-input vector shaders used FP32 fused multiply-add and Q5_0 and Q8_0 used FP32 dots. No device or replacement weights were used. Peak 44.0°C. N077 remains open for actual dispatch evidence.

## 09:04 Pacific follow-up · Cascade regression capture

The [updated evaluator](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/d47fa53/research/v3/README.md#exact-answer-regression-checks) preserves IDs before first-line formatting. Independent small Llama CPU controls matched all eight inputs and 64 greedy decisions. Five negative checks passed, including detection of an altered last token despite identical displayed answers. Peak 45.1°C. No historical V2a ID comparison is possible from the archived first lines alone. N013 remains open.

## 09:07 Pacific follow-up · HexEngine query rounding

[CPU arithmetic replay](results/dec21-device.md#query-arithmetic-replay-across-blocks) identified consistent candidates on blocks 0 and 26. Signed 8-bit activation groups closely reproduced GEMV. Rounding the Q4_K scale, minimum, product, difference and projection output separately to half precision reproduced HMX more closely than FP32 replay in all three block 26 histories. Peak 47.5°C across development. This is evidence about the saved first rows. N092 and N093 still require matched inputs and a selective DSP operation respectively.

## 09:09 Pacific follow-up · Block 26 residuals

[Feed-forward replay](results/block26.md#does-the-earlier-residual-matter) reproduced archived HMX first rows within 0.093 L2 on three histories. In the selective rounding simulation, using the GEMV residual for both normalization and addition reduced the gap to GEMV from 87.53–176.64 to 8.53–9.06. Changing normalization alone worsened the prose result. Compare both branches on a supervised capture before attributing the discrepancy to normalization. These were CPU simulations only. Peak 43.6°C.

## 09:11 Pacific follow-up · Selective diagnostic

The [extended private build](results/trace-preflight.md#block-26-output-check) covers block 26 input, normalization and output. Host and DSP library linked with the expected import set. Offline checks detected unpatched inputs and rejected five malformed captures. No device session ran. Peak 41.7°C. N093 and N094 remain pending supervised measurements.

## 09:14 Pacific follow-up · Multi-model CPU runtime

Parent objective 50 passed, bringing the parent tracker to 89 of 120. The overnight count remains 112 of 120. The [same library](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/8ad2e26/SME-REPACK.md) handled both Qwen2.5 and an isolated Llama 3.2 1B Q4_K_M fixture. The latter was requantized locally from Q4_0. Its 24 full logit arrays matched stock on the identical fixture. This does not establish quality relative to the source model.

On cores 6–9, four capped threads, four alternating pairs and FP16 KV, the Llama fixture improved from 148.48 to 174.63 prompt tokens/s at pp128. Paired median +17.34%, range +17.22% to +18.21%. The tg8 median moved from 51.83 to 51.68 tokens/s, with all four pairs slightly slower. No default changed. Peak 51.3°C. The private fixture remains on disk with 142.5 GiB free. At 17:11 UTC both PRs remained open, with one approval on #35252.

## 09:17 Pacific follow-up · Decode kernel

Parent 48 now has separate kernels, bringing the parent tracker to 90 of 120. The [NEON decode experiment](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/7f660f4/SME-REPACK.md#separate-single-token-kernel) matched upstream in all 80 timed graph pairs. Median paired throughput changes ranged from −10.33% to +1.59%. Keep upstream decode. Build and graph peak 47.1°C.

The stock Qwen2.5 check completed. The combined candidate stopped before its first token on 12.4% application-slice memory pressure at 41.1°C. No test-group OOM kills. Neither a retry nor the subsequent Llama case ran. The two-model results above use the earlier module and upstream decode. Full-model validation of the new generation kernel remains open.

## 09:18 Pacific follow-up · Memory pressure evidence

The interrupted candidate peaked at 1,185,259,520 bytes charged to its service. The service recorded zero high, maximum, OOM and OOM-kill events. The 12.4% reading belonged to its shared parent. The available record cannot identify which process caused the stalls. No retry. [The updated guard](ISOLATION.md#memory-pressure-history) now keeps the last 61 memory checks per case, including host and ancestor readings. All 37 tests passed at a sampled peak of 44.8°C. The test service produced nine local samples. All stop thresholds remain unchanged.

## 09:22 Pacific follow-up · Vulkan precision

[Direct quantized matrix shader audit](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/8322407/VULKAN-PRECISION.md#direct-quantized-matrix-shaders) validated 12 offline specializations. Mixed dot products can return FP32 and then round to FP16. The new private diagnostic captures a shader identifier alongside the pipeline name. The parser accepted 24 synthetic dispatches and rejected 12 malformed sets. Peak 45.5°C. N076 and N077 still lack per-dispatch device records.

## 09:26 Pacific checkpoint · IQ4 and remaining gates

[IQ4_NL and IQ4_XS](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/fb11612/SME-K.md#batched-iq4-tiles) matched the ARM reference on 49,152 outputs after correcting the NL pair reduction. The earlier NL panel changed 17,986 of 24,576 values on these longer rows. Batching eight SME products improved median tile throughput by 13.1–16.6% across the eight format and size combinations against identical arithmetic with separate streaming regions. This excludes input quantization and model execution. Peak 42.4°C.

The overnight list stands at 112/120. Parent task 47 brings the original tracker to 91/120, closing 13 of the 42 originally open objectives. At 17:26 UTC #35252 remained open with one approval and HexEngine #2 had no reviews. No new submission. Storage remaining 142.5 GiB. No benchmark service running.

The eight outstanding items above remain gated by missing historical tokens, unavailable original weights, supervised device work, failed split accuracy and the upstream merge. Start the next supervised session with FastRPC teardown tracing and confirm clean shutdown before DSP comparisons. Check parent memory pressure before loading any models. Keep the upstream CPU generation path enabled.

## 09:28 Pacific checkpoint · FastRPC observation

A [private observation build](patches/listener-deinit.md#observation-build-for-supervised-diagnosis) now distinguishes DEINIT from missing session state without clearing error 107. The simulated loop correctly reported 400 and 200 cases respectively. The journal parser rejected ambiguous cases and reproduced all 31 archived classifications. Sampled peak 42.8°C. No live cause established. The next device test still requires supervision.

## 09:30 Pacific checkpoint · Qwen4 layer isolation

The [same-input projection diagnostic](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/a65026a/accelerators/THREAD-DRIFT.md#same-input-projection-checks) compares CPU and worker tails before replacing selected layers. A CPU fixture verified all 16 combinations and the ordinary split path. Eight launch checks passed. Development peak 43.6°C, disk free 142.4 GiB. No model or DSP execution. After supervised shutdown validation, first verify paired logits with all CPU outputs retained. N098 remains open.

## 09:32 Pacific checkpoint · Cascade token verification

The [Cascade checker](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/6703fdd/research/v3/README.md#pair-identity-and-stopping-decisions) now separates emitted IDs from end decisions and checks paired launch settings. New captures also fingerprint four library files. Replaying the saved small Llama controls matched 64 decisions and rejected nine invalid pairs, with synthetic library identities for the new format. Peak 37.0°C. The original V2a logs still lack token histories for N013.

## 09:34 Pacific checkpoint · VTCM

[Extended weight-ring tracing](results/trace-preflight.md#weight-ring-reuse-across-inputs) now measures each slot separately so a future trace can distinguish shared target addresses from gaps between transfers. Private host and DSP build and import checks passed. Seven parser tests passed. Peak 37.8°C and 142.4 GiB free. N094 still needs a supervised capture. Both upstream PRs remained open at 17:32 UTC.

## 14:09 Pacific supervised follow-up · FastRPC

[Live observation](patches/listener-deinit.md#supervised-observation-on-december-21) established that the listener saw DEINIT under the mutex in one error 107 shutdown. After resolving a private build's shell lookup failure, the DSP returned all 12 vectors byte-identical to the prior capture. Process exit zero masked the journal failure. Device work stopped at that point. Peak 45.9°C, 142.4 GiB free. No candidate fix or additional accelerator test ran. Both upstream requests remained open at 22:08 UTC.

## 14:11 Pacific supervised follow-up · FastRPC correction

[One live candidate session](patches/listener-deinit.md#supervised-correction-test-on-december-21) took the explicit DEINIT stop branch and completed shutdown without error 107. All 12 vectors matched the observer byte for byte. Peak 49.8°C, 142.4 GiB free. Five offline negative checks passed. This was an isolated library test. Restart and multiple-handle behavior remain unverified.

## 14:13 Pacific supervised follow-up · Repeatability

The [shutdown series](patches/listener-deinit.md#repeated-supervised-shutdown-tests) stopped after two of ten sessions. One clean shutdown, then DSP bad state 0x8000040d. Neither took the error 107 correction branch. Both matched all 12 vectors, with no memory pressure events. Peak 50.5°C on device and 51.3°C during offline verification. No further device runs. Keep the correction private pending investigation of the separate failure.

## 14:18 Pacific supervised follow-up · Last-handle correction

The [second FastRPC candidate](patches/listener-deinit.md#last-handle-exit-candidate) completed 10/10 independent Qwen2.5 sessions with 120/120 identical vectors. Five took the DEINIT branch. Five retained a bad-state diagnostic alongside a successful final exit. Both handles closed successfully in a separate two-handle probe. Device peaks were 52.5°C for the series and 53.2°C for the handle check. Offline verification reached 56.3°C. Free space 142.4 GiB. This is a private test library. Same-process restarts, overlapping closes and interpretation of coincident faults remain open.

## 14:30 Pacific supervised follow-up · 115 of 120

[Five active engineering objectives](ACCELERATION.md). N092, N093 and N094 now have live evidence. The parent tracker is at 92/120. On identical first-row inputs, HVX query peak error was 1.91e−6 and HMX 0.005168 versus CPU. Selective rounding reduced block 26 output distance to GEMV by 55.1% on one control. The VTCM trace measured full overlap of destination ranges on consecutive inputs. All four HexEngine sessions shut down cleanly.

The Qwen4 control was stopped on DSP response timeouts at a sampled peak of 50.5°C. No retry. Its host library lacked Queue Monitor support. A combined build and offline preflight checks passed. No new end-to-end result. Remaining overnight items are N013, N076, N077, N098 and N114.

## 14:41 Pacific supervised Qwen4 follow-up · 116 of 120

[Qwen4 results](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/ebbe1c2/accelerators/THREAD-DRIFT.md#supervised-layer-isolation-and-timing) close N098 and parent tasks 39 and 40 at short scope (94/120 parent objectives). After approval, 28 sessions with the corrected Queue Monitor runtime completed cleanly. Four selective splits preserved four 16-token continuations. Layers 1 and 3 changed 166 tail expert sets while preserving tokens. Three sessions showed lower aggregate throughput at 9.21 versus 9.87 output tokens/s including prompt time. Keep the CPU default. Next test unseen prompts and profile decode. Follow-up peak 52.5°C, 141.0 GiB free. N013, N076, N077 and N114 remain open.
