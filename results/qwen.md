# Qwen dense model probes

The [pinned Qwen downloads](../scripts/models.sh) passed SHA-256 verification. Inputs came from [a deterministic train timetable](../scripts/fixtures.py). The local Balanced profile, fixture and kernel differ from the upstream environment.

## Qwen2.5 1.5B Instruct Q4_K_M

The thermal guard sampled a maximum of 56.6°C during the timing runs. Context was 4096 with Q8_0 KV, default CPU fraction 0.20 and the sketch head.

| Phase | Observations in tokens/s |
|---|---|
| 512-token prefill after warm-up | 3309.2, 3317.9, 3302.6 |
| 64 decode steps after 64 tokens, independent processes | 183.5, 182.0, 182.4 |

All three prefill trials predicted token 1084. A separate 64-step verification run found zero sketch versus full INT8 top-token mismatches across 65 decisions. That verification includes the prefill prediction and has extra scoring overhead.

[CPU versus HMX prefill](q25-64.json) found two different top choices on 64 positions. The CPU choice was always in the top five. At position zero the CPU margin was 0.15815, and at position 37 it was 0.00953. The last position agreed on 576, also the next token in all three pp64 timing trials.

| Internal prefill vs sequential decode | Same top token | Worst hidden cosine |
|---|---:|---:|
| Default, first token 6471 | 62/64 | 0.871589 |
| Replace first token with 151643 | 63/64 | 0.883777 |
| CPU fraction zero | 61/64 | 0.869501 |
| Split FFN prefill | 62/64 | 0.868332 |

Row zero had the largest relative hidden-state error in each run. Disabling CPU sharing did not remove it. The two comparisons use different references and their mismatch counts alone cannot locate the first divergent operation.

## Qwen3 8B Q4_K_M

Image compilation took 22.7 seconds and produced a 5849.1 MiB image. The CPU reference reached 82.6°C and was stopped by the 80°C guard before yielding a comparison. No DSP result or throughput claim is available for this model.
