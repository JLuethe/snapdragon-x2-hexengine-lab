# Qwen2.5 first-position divergence

**The largest first-position change occurs inside block 26 of 28, counting from zero.** A first-token workaround substantially reduces KL against llama.cpp. It still changes later winners. Keep both experiments opt-in.

## What the layer trace shows

Using the Qwen2.5 1.5B Q4_K_M image, we recorded position zero from M=64 batched HMX and M=1 GEMV. The DSP dump API requires the CPU feed-forward share to be zero. Production measurements below use 20%. [First-row traces](trace.json) include every block's final residual for the control. The other histories sample early blocks and the late transition. These are repeated prefix evaluations, with each dump starting at position zero.

| First row | Cosine at FFN norm | After down projection and residual | After final norm |
|---|---:|---:|---:|
| Train records | 0.9999995 | 0.9178 | 0.8695 |
| Prose | >0.999999 | 0.8944 | 0.7516 |
| Code | >0.999999 | 0.9236 | 0.8937 |

The control GEMV residual has L2 norm 10,134 before the feed-forward addition. A projection of norm 9,600 cancels most of it, leaving a norm of 591. Differences that were small relative to the incoming residual become large relative to the result.

[CPU replay](replay.json) uses the original GGUF matrices dequantized to FP32 and each path's measured normalized input and residual. Applying symmetric 256-value activation rounding at both projections reproduced the GEMV block output within 0.009 L2 on all three cases. Applying rounding only to the input shared by gate and up moved the control output 420.4 from the floating-point replay. Applying it only before down moved the output 9.2. This identifies a sensitivity to arithmetic. It does not establish a defective DSP instruction or prove one path is closer to unquantized model weights.

## Matched histories

Each control scores 64 positions. Each original prose or Python sample scores 128. The [data](windows.json) include first position, remaining positions, every mismatch index, worst row and next-token perplexity for 63 or 127 targets. Comparisons use identical tokenizer output and no cross-document targets. CPU is llama.cpp 5ceda6d with F16 KV. HexEngine uses Q8 KV and the full INT8 head for scoring. The M=1 logits stayed byte-identical across all Qwen experiments.

| Model and history | CPU perplexity | HMX perplexity | GEMV perplexity | HMX CPU winners |
|---|---:|---:|---:|---:|
| Llama control | 210.634 | 210.446 | 209.409 | 62/64 |
| Llama prose | 21.489 | 21.331 | 21.499 | 126/128 |
| Llama code | 5.538 | 5.553 | 5.558 | 124/128 |
| Qwen control | 6.156 | 5.922 | 6.048 | 62/64 |
| Qwen prose | 18.471 | 18.053 | 18.242 | 114/128 |
| Qwen code | 3.881 | 3.848 | 3.799 | 125/128 |

Mean KL in nats from CPU to each Qwen prefill path follows. Lower is closer to this CPU reference.

| History | Original | First token via GEMV | Block 26 rounding |
|---|---:|---:|---:|
| Control | 0.026875 | 0.005249 | 0.008199 |
| Prose | 0.039335 | 0.012452 | 0.012972 |
| Code | 0.009339 | 0.005239 | 0.008066 |
| CPU winners across 320 rows | 301 | 303 | 302 |

The host workaround replaces the first 64-row step with one GEMV and 63 HMX rows. It removed the control mismatch at zero and introduced one at 16. The second experiment rounds only the first position at the block 26 feed-forward input in the DSP shared library. Its prose first-row KL fell from 3.3982 to 0.0297. The other two first-row winners still differed. Three short documents are insufficient for a general quality claim.

## Cost and reproducibility

Three alternating pairs of fresh processes per experiment, one warm-up then three measured repetitions per process. Median pp512, sketch head, same next winner in all 36 measurements. First-token GEMV moved 3313.6 to 3209.7 tokens/s (−3.14%, 5.0 ms added). Layer rounding moved 3312.7 to 3291.0 (−0.66%, 1.0 ms added). Small differences include compiler layout and scheduling noise. Highest sample across these timings was 48.4°C. Highest window test reading was 52.7°C.

Use [the build environment](build.md), original local model fixtures, local/ref built from scripts/reference.cpp and the pinned HexEngine checkout at 9ce915e. All launchers expect the lab root with the existing FastRPC and SDK variables. The shell scripts use a separate guard for each worker. Stop at failed checks. Inspect each smoke result before expanding. Keep all generated files under local.

1. Prepare local/fixed with unmap-before-close.patch and capture.patch. Run scripts/windows.sh build to apply gemv.patch in a separate copy. Run scripts/windows.sh with a model (llama or q25) and then a case (control, prose or code). Control must pass first.
2. Run scripts/first-gemv.sh build and then the same script once per Qwen case, control first. Run scripts/first-bench.sh first for the host comparison.
3. Run scripts/trace.sh build and then scripts/trace.sh control 0. Other instruction groups are listed below. Use scripts/trace.py with the result directories and scripts/replay.py for analysis. Use local/py/bin/python with one BLAS thread and a foreground guard.
4. In a separate clean local/q8test checkout apply [layer26.patch](../patches/layer26.patch) with strip level one. Build under the guard with scripts/build.sh local/q8test. Check scripts/layer26.sh verify, then smoke, control, prose and code in separate steps. Run scripts/first-bench.sh layer26 for timing. Run scripts/window-report.py to regenerate the joint table.

The layer-specific library is a diagnostic build for this model alone. It has no runtime switch. Keep it outside the regular DSP search path. The host and sampler matched baseline byte for byte. The DSP import set was unchanged. The journal confirmed the diagnostic library loaded. The two-token smoke matched both CPU winners, with one disagreement against M=1. The shared object SHA-256 was 22773a8a0dd891f76e6caed2c403f976250deb0f83b439c861e8268e20b8b5f4.

| Case | Instruction groups, one per launch |
|---|---|
| Control | 0 · 1,2,3,4,5,6,10 · 21,32,43,54,65,76,87 · 98,109,120,131,142,153,164 · 175,186,197,208,219,230,241 · 252,263,274,285,296,307,308 |
| Prose and code | 10,21,32,285,296,307,308 |
| All three | 286,287,288,289,290,291,292 |

One metadata reader encountered the exclusive lock. Its saved traces were analyzed afterward without rerunning the DSP. The first trace fixture also needed whitespace normalization before launch.
