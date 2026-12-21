# Which projection should retain precision?

The [102 CPU replays](projection-ablation.csv) isolate gate, up and down activation rounding on six recorded inputs at Qwen2.5 block 26. Each row uses the original quantized weights decoded to FP32. The reference is the same arithmetic with FP32 activations and accumulation. This measures sensitivity within a block. It does not establish end-to-end accuracy or identify instructions on the DSP.

| Activations quantized | Median change in residual L2 |
|---|---:|
| Gate | 228.99 |
| Up | 357.56 |
| Down | 8.75 |
| Gate and up | 576.06 |
| Gate and down | 230.72 |
| Up and down | 360.39 |
| All | 576.51 |

Keeping the up input in FP32 with the other two inputs quantized reduced the median error by 60%. Keeping both gate and up inputs in FP32 reduced it by 98.5%. The two projections share the normalized input. First test retaining one high-precision buffer for both. The cost of reading higher precision twice on device remains unknown.

With all activations quantized, reducing scale precision alone to FP16 at gate, up or down changed the residual relative to ordinary quantization by median L2 0.28, 0.26 and 0.84. An intentionally severe clipping stress test at code 96 increased that change to 1493, 1417 and 2257. There is no evidence that the real device clips at 96. Rounding the running sum to FP16 every 32 products changed the result by 5.16 in the first stage, 19.49 in the last and 24.33 together. This isolates accumulation from activation rounding.

[Archived first disagreements](branchpoint.json) across ten independent histories showed median 95 common tokens in the top 100, median top-100 L1 distance 0.11357 and median full-distribution TV 0.06212. The earliest output disagreement was at position 1. The residual traces have no per-layer language head results, so the earliest layer that flips a predicted winner is unknown.

Reproduce from the lab checkout using the compiled helper from scripts/accumulation.sh and a guarded, single-core run of local/py/bin/python scripts/projection-ablation.py. Inputs are the six position-zero traces from the [precision study](precision.md). Peak sampled temperature was 43.2°C. No weights or private prompts are included.
