# December 21 device checks and replay boundaries

## One live Hexagon session

The [host generator](../scripts/persistent-host.py) changes the first ID in a fixed 64-ID control from 6471 to 220 and back. One CDSP session produced 12 [vectors](persistent.csv) across normalization (PC 0), query projection (PC 1), GEMV (phase 0) and HMX prefill (phase 1). All four first-row vectors changed on B and exactly matched A on return. This tests repeated program use within one session. It says little about long-lived KV state.

The [CPU reference](../scripts/persistent-report.py) used FP32 normalization and a query projection with bias. Query NMSE was 7.04e−6 and 4.40e−6 on GEMV versus 1.02e−7 and 8.93e−8 on HMX for A and B. Input normalization already differs and the two paths process different batch shapes. A matched-input HMX/HVX instruction comparison remains open.

The process returned zero at a sampled peak of 43.6°C. The journal recorded FastRPC error 107 at listener_android.c line 190 after module close and before listener exit. The ordering is consistent with a teardown race. Causation remains unproven. Device work stopped. Preserve listener errors and require supervised shutdown validation before another device run.

The same 8 MiB grant covered the sequence. From logged ring sizes and the pinned planner, decode reserves 4,751,360 + 4 × 909,312 = 8,388,608 bytes. Prefill reserves 3,473,408 + 2 × (1,703,936 + 483,328) = 7,847,936 bytes. Only the grant and ring configuration were observable. A live allocation high-water trace still requires instrumentation.

## Offline Qwen2.5 analysis

The [logit lens](lens.csv) applies the final RMS normalization and shared INT8 vocabulary head with a residual correction to saved first-row hidden states. In the fully captured control, GEMV and HMX winners agree through zero-based block 25. Block 26 gives 4523 versus 12567. Block 27 gives 264 versus 279, also reproduced from saved final normalization. Sparse prose and code traces differ at 26 too. Prose reconverges at 27. This identifies a change in projected winners. Earlier arithmetic differences can still matter.

[Teacher-forced replay](presets.csv) used the same 11 histories and 1,344 positions for each full preset. KL is weighted by position from CPU to candidate.

| Path | Winner changes | Mean KL |
|---|---:|---:|
| HMX | 60 | 0.037655 |
| First token GEMV then HMX | 50 | 0.010652 |
| GEMV | 51 | 0.007729 |

The [selective block 26 patch](../patches/layer26.patch) has only three archived histories. It changed 18 of 320 winners versus CPU. Control first-position KL fell from 1.397 to 0.202 but the winner remained wrong. Saved final logits support a pipeline comparison only. An intermediate output from that selective DSP operation is still needed. No preset is cleared for independent generation.

## Supervised reproductions only

Run the [memory screen](../scripts/model_budget.py) with the exact GGUF inputs before considering a launch. [Estimates](model-budget.csv) assume one CPU copy, two total copies for Vulkan and three for OpenCL with 4 GiB scratch, 1 GiB cushion and a ceiling of min(33 GiB, available minus 6 GiB). Qwen4 Q4_K_XL fails all full-residency screens. Cascade V2a fails both accelerator screens. Retain projection-only tests for those models.

After shutdown investigation, start with the small Llama 1B Q4_0 and the OpenCL lab's b99e823 handoff.cpp in a fresh build directory. Use the isolated runner, AC and telemetry checks, 10 GiB RAM ceiling, 2 GiB growth and a 60 second timeout per case. Confirm exactly one device module in the load log. Use a fixed file of 64 decimal IDs, two cores, LAB_SHORT_CONTROL=1 and LAB_DIAGNOSTIC=1. Pass the model, backend name and ID file as the three arguments. Compare cpu-control, Vulkan0 and GPUOpenCL in separate runs. Set LAB_CPU_NORM_ATTN=1 initially. Verify actual dispatch and restored CPU positions, full-vector NMSE and both winners against the short controls before timing.

For the supervised attention variant, remove LAB_CPU_NORM_ATTN entirely on the same short input. Confirm KQV placement by trace. Abort on a changed winner, failed numerical gate, device error, memory pressure or lost telemetry. Leave long contexts and previously unstable configurations disabled. No full-model or resident-attention job was launched by this recipe.

## Query arithmetic replay across blocks

[CPU replay](../scripts/query-replay.py) holds the recorded normalization output fixed for each path, then compares simulated Q4_K query projections against that path's archived first row. This separates the projection from earlier normalization differences. Each path uses its own input. No new device calls were made.

The [192 comparisons](query-replay.csv) cover 16 choices per vector, two paths and six observations. Block 0 records A/B/A, so only two inputs are distinct. The additional check uses block 26 control, prose and code histories. Phase 0 is GEMV and phase 1 is batched HMX. The same choice minimized replay NMSE for each path across both blocks.

| Block and path | Closest CPU replay | NMSE range against device | Worst absolute gap |
|---|---|---:|---:|
| 0 GEMV | Signed 8-bit groups of 256, FP32 weights and output | 1.91e−14 to 4.20e−14 | 3.06e−5 |
| 26 GEMV | Same | 2.18e−14 to 2.59e−14 | 1.44e−6 |
| 0 HMX | Recorded input, separate half rounding, half output | 9.32e−12 to 7.17e−11 | 4.89e−4 |
| 26 HMX | Same | 9.21e−10 to 9.47e−10 | 4.89e−4 |

The script first verifies that dequantizing the raw codes, scales and minimums in FP32 reproduces every weight returned by the loader. The f16 weight variant rounds that final weight. The staged variant rounds the group scale and minimum to binary16, then rounds the difference of code times scale and minimum. The separate variant additionally rounds the product before subtraction. All use a CPU FP32 matrix-vector product. Output rounding, where requested, precedes FP32 bias addition.

For block 26 HMX, replaying with separate rounding and half output reduced the residual NMSE by about 141–153× relative to plain FP32 replay. This supports testing weight reconstruction as a source of divergence alongside activation quantization. It does not establish the DSP's internal instruction sequence or improve accuracy against a language reference. The selective normalization patch and matched-input test still need live traces.

Run from the lab checkout with the existing private A/B/A directory, local block 26 traces, Qwen2.5 GGUF and pinned 9ce915e tools. Final replay peaked at 44.0°C. Earlier block 0 development peaked at 47.5°C.

```bash
bash scripts/isolated-run.sh "$N/query-check" 2 1 30 taskset -c 0 uclampset -m 0 -M 380 \
  local/py/bin/python scripts/query-replay.py "$N/persistent-dsp"
cmp "$N/query-check/out" results/query-replay.csv
```
