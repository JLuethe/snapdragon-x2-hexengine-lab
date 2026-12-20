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

### Supervised recovery plan

The failed CPU run used six workers on cores 6–11. It recorded 79.1°C before the first cutoff sample of 82.6°C. The lab did not restart Qwen3. A [guard test](../scripts/test_guard.py) replays those values against a disposable sleep process. With the default 80°C threshold the guard includes the 82.6°C sample in its peak. With `--stop-c 75` it stops at 79.1°C without waiting for another reading. This is a synthetic replay. Actual thermal ramps may differ.

For supervised review, first run the no-load preflight in the morning report. A lower-power reference would need both the worker count and CPU affinity reduced. Start with one worker on core 0 and two IDs, with external power, a 75°C guard and 0.2-second polling. Review the temperature trace and full-vocabulary finiteness before a larger run. Keep the original failed directory intact. Check the DSP memory budget including the 4,063.5 MiB tile segment and KV before considering any DSP launch.

### Offline address-space check

[Header and manifest calculations](address-budget.json) use the 3,840 MiB unsigned process budget in the pinned host. The runtime replaces the file's 1,024-slot default with the requested context. At a nominal 20% CPU share, the host rounds the CPU slice to 2,560 of 12,288 neurons. It disables whole-FFN DSP prefill automatically on this image. The 14 DSP weight arenas occupy 3,395.4375 MiB. Fixed workspace adds 9 MiB.

| Context | Q8 KV MiB | Remaining MiB |
|---:|---:|---:|
| 128 | 9.5625 | 426.0000 |
| 512 | 38.2500 | 397.3125 |
| 2048 | 153.0000 | 282.5625 |
| 4096 | 306.0000 | 129.5625 |
| 8192 | 612.0000 | −176.4375 |

At 4096 slots, a 15% CPU share exceeds the limit by 71.3125 MiB. At 25% the estimate leaves 263.5 MiB. Forcing whole-FFN prefill exceeds it by 539.75 MiB. Increasing CPU share may increase CPU heat. The calculation cannot establish actual mapping success or thermal suitability.

Run scripts/address_budget.py under the guard in the lab checkout. scripts/test_address_budget.py compiles the pinned host's packing routine through the address check and omits all RPC allocation and execution. The 12 packing cases matched arena count, mapped weight bytes, KV bytes and budget decisions. Two 4096-slot controls also matched the original Llama and Qwen2.5 runtime logs. The Qwen3 check read metadata only.
