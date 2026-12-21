# Block 26 precision replay

The [archived DSP traces](precision.md) contain the first position of three different histories, each from the GEMV and HMX paths of Qwen2.5 1.5B. CPU simulations hold each path's recorded normalization output and incoming residual fixed. The replay uses FP32 weights decoded from the same Q4_K_M GGUF. These simulations cannot tell us which instructions the device executed.

## Quantization versus rounding

[48 combinations](accumulation.csv) vary activation quantization at both projections and accumulator precision at gate/up and down. The C routine performs FP32 products and additions in order, without contraction. Its low-precision mode rounds the running sum to binary16 after each group of 32 products. The symmetric activation codec operates in groups of 256.

| Change from the all-FP32 replay | Median residual L2 change across six inputs |
|---|---:|
| Activation quantization alone |576.51|
| Gate and up rounding alone |6.49|
| Down rounding alone |20.54|
| Both rounding stages |22.99|

With quantized activations and FP32 accumulation, replay was within 0.019 L2 of all three GEMV traces. With unquantized activations and FP32 accumulation, replay was within 3.36 of all three HMX traces. Priority should go to the activation path. If only one accumulation stage can be upgraded in this simulation, retaining full precision on down leaves less error. No DSP change or end-to-end quality improvement follows from this test.

## Key and value storage

The [CPU codec](../scripts/kv-replay.py) compared a symmetric signed-byte plane with a binary16 scale per 32 values against direct binary16 storage. It used the block's first-position key and value projections before any cache write. All [12 vectors](kv-replay.csv) had lower reconstruction error with FP16. Median NMSE fell from 1.089e−4 to 2.324e−8. A 256-element row increased from 272 to 512 bytes before page alignment. The change would add 1.875 MiB for one layer's key and value storage at 4,096 positions. No live cache, attention or perplexity test was performed.

## Reproduce

With H and O set to the HexEngine and OpenCL labs, the original stage files and local Python environment available, run from H.

```sh
bash scripts/accumulation.sh
OPENBLAS_NUM_THREADS=1 bash "$O/probe-guard.sh" taskset -c 0 local/py/bin/python scripts/kv-replay.py >results/kv-replay.csv
python3 scripts/precision-report.py
```

Sampled peak 42.8°C for the block replay and 40.3°C for the cache simulation.

## Does the earlier residual matter?

Yes. In [39 CPU simulations](ffn-rounding.csv), the effect depended on both uses of the incoming residual. It feeds RMS normalization for the gate and up projections and is added back after the down projection. The table reports first-row L2 distance to the archived GEMV output at PC 296. Each column uses the same simulated selective rounding of the normalized gate and up input before conversion to a half tile.

| History | Both inputs from HMX | GEMV for normalization only | GEMV for addition only | Both inputs from GEMV |
|---|---:|---:|---:|---:|
| Control | 135.19 | 63.36 | 76.70 | 9.06 |
| Prose | 87.53 | 117.45 | 32.86 | 8.72 |
| Code | 176.64 | 169.36 | 10.74 | 8.53 |

For prose, substituting the normalization input alone increased the distance. For code, substituting only the skip connection removed most of it. Consistently reducing the gap required changing both uses together. Treat the substitutions as controls for upstream error propagation. They need stored GEMV data and cannot serve as a deployed fix. The next device comparison should capture PC 291 alongside PC 292 and PC 296. A close normalization match alone cannot establish block output agreement.

### Replay checks

The [script](../scripts/ffn_rounding.py) reuses the [query rounding model](dec21-device.md#query-arithmetic-replay-across-blocks) on the three Q4_K projections. It checks all decoded weights against the GGUF reader. A 32-lane sum of squares followed by a tree reduction reproduced the recorded HMX normalization tiles exactly after FP16 conversion on all three rows.

| History | FP32 replay vs HMX | Round only activation tiles vs HMX | Round tiles and weights vs HMX | Signed 8-bit activation replay vs GEMV |
|---|---:|---:|---:|---:|
| Control | 3.131 | 4.377 | 0.088 | 0.0088 |
| Prose | 2.457 | 4.094 | 0.093 | 0.0059 |
| Code | 3.363 | 4.679 | 0.072 | 0.0025 |

Each column uses the corresponding path's own recorded PC 291 residual and PC 292 normalized input. The FP32 replay uses decoded GGUF weights. The tile model rounds gate, up, SwiGLU and down outputs to FP16. Weight rounding also rounds scale, minimum, product and subtraction separately. The GEMV approximation rounds activations in groups of 256 before both stages. CPU matrix products use FP32 and SiLU uses NumPy. Only the first row is available for the overflow guard, which uses two rows on device. No simulated row required scaling.

In the CSV input 0 denotes the GEMV trace and 1 the HMX trace. The first table uses input 1 before_tile, swap_norm, swap_skip and input 0 before_tile respectively. The after_tile control rounds the already stored half input. The l2_float column compares with the FP32 replay for the indicated input. These values measure agreement with historical device outputs. The selective operation itself still requires a device capture.

Reproduce from the lab root with the archived local traces and pinned Qwen2.5 environment. Final peak 37.0°C, development peak 43.6°C.

```bash
bash scripts/isolated-run.sh "$N/ffn-check" 3 1 40 taskset -c 0 uclampset -m 0 -M 380 \
  local/py/bin/python scripts/ffn_rounding.py
cmp "$N/ffn-check/out" results/ffn-rounding.csv
```
