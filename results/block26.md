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
