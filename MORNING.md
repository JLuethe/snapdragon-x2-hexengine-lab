# Snapdragon X2 morning report · 20 December 2026

**Keep HexEngine's 20% CPU share for the Llama 1B control and keep Cascade V1 as the general default.** The first two HexEngine throughput results were close to Kobo's published numbers on a second machine. The short fixed-history comparisons still have numerical differences. Cascade V2b improved agreement with BF16 on prose but did not improve the full code result.

[Checklist](OVERNIGHT-BACKLOG.md) · [Run and revision index](RUN-INDEX.md) · [Project checkpoints](PROGRESS.md)

## Throughput and accuracy

[The Qwen2.5 layer trace](results/precision.md) isolated a large cancellation in block 26. First-token GEMV improved CPU winner agreement from 301 to 303 of 320 with 3.14% lower prefill speed. Targeted DSP rounding reached 302 with a 0.66% cost. Keep both diagnostic builds separate.

[Paired streaming](results/paired.md) started with 512 prompt tokens. HexEngine sketch reached 210.1 tokens/s on Llama and 158.2 on Qwen2.5. All 65 tokens agreed across CPU F16 and Q8 KV, HTP0 and both HexEngine heads on each structured prompt. CPU decode varied markedly with scheduling.

Balanced power on the Zenbook A16 with Linux 7.3.8-25-omarchy-ssdtest. [Kobo's reference](https://github.com/abdelkareemkobo/hexengine/tree/9ce915e13ab374f32b5641eaa917db656f88ef1c) used different power settings and a different kernel. Input identity across machines is unconfirmed. Values below are tokens/s. The local column uses three warm prefill measurements and median generation over three fresh processes with a 64-token starting history.

| HexEngine v0.2 | Published pp512 / tg64 | Local pp512 / tg64 | CPU winners retained on 64 fixed positions |
|---|---|---|---|
| [Llama 3.2 1B](results/llama1b.md) | 5155 / 247–254 | 5155.5 / 260.7 | 62 |
| [Qwen2.5 1.5B](results/qwen.md) | 3251 / 179–181 | 3309.9 / 182.4 | 62 |
| Qwen3 8B | 516.5 / 36.1 | Stopped during CPU reference | No score |

The [tuned 12-thread CPU](results/timing.csv) averaged about 1,990 pp512 on Llama in a separate synthetic benchmark. The [five-backend ledger](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/348125d/results/x2/combined.md) keeps incompatible protocols separate. No cross-backend speed ratio is claimed from unmatched histories.

- The [FFN sweep](results/shares.md) measured 262.5 tokens/s at the default split and 193.0 with the full INT8 head. The 12.5% CPU share changed the generated response on every trial.
- On Qwen2.5, the first position accounts for [81.2% of the total KL](results/teacher-forcing.md). Turning off the CPU FFN share did not eliminate the outlier. Both small models retained the CPU winner among the top five on the original 64-position controls.
- [Oryon SME](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/4d9fd67/results/overnight/sme.md) reduced core 6 block time from 450 to 107 ns with a NEON transpose. This measured exact integer block products in cache. End-to-end gains remain unknown.
- [Turnip PR 35275](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/9789a4d/results/overnight/revisions.md) changed mean Llama pp512 by +0.57% with overlapping sample ranges. This did not reproduce the Windows Qwen3 result.
- Stock OpenCL at a1b437e still rejected Rusticl subgroup discovery. The portable build passed 14 small matrix checks and eight additional operator checks. On a short 64-ID control, warm OpenCL prefill took 215.157 ms and llama.cpp Hexagon took 27.148 ms with CPU attention. Both transferred state to CPU with matching next tokens. Generic kernel settings do not establish the gains from Qualcomm-specific paths.
- [Cascade V2b](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/12a6341/research/v2/DECISION.md) matched the V1 byte count and every unchanged tensor. In 10,200 scored positions per corpus, mean KL fell from 0.089199 to 0.057879 on prose and moved from 0.030095 to 0.030337 on code. Both worst code outliers were reproduced at chunk 20, position 410. V2b had higher perplexity on both corpora. The [longer timings](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/5ded379/research/v2/DECISION.md) showed differences below 0.6% at pp512 and tg128. No V2a or V2c weights were built. The [128-record routing comparison](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/5dbfa7a/research/v2/ROUTING.md) still missed 140 V1 and 141 V2b layer–expert pairs across 4,936 tokens per model. The models shared 85.5% of selections. Peak was 53.9°C.
- [Qwen4](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/1c3516b/accelerators/HANDOFF-ANALYSIS.md) had 55.768 ms of measured Q8 projection time in a 591.12 ms short profiled prompt. Hiding half of that work allows about 116 µs overhead per product. This is a bound. In a [new single-projection benchmark](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/e535130/accelerators/ASYNC-TAIL.md), overlapping independent CPU work with HTP finished sooner in 89 of 96 unpadded synthetic pairs. Replaying the real four-row QKV and gate output kept the first CPU winner but changed 44 of 157 expert sets. Padding changed 48. Full-model asynchronous speed remains unmeasured. The [new CPU startup probe](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/5197473/accelerators/HANDOFF-ANALYSIS.md) measured lookup page touches separately at 8.18 s and 1.10 s with different initial residency. The earlier server did not record this phase separately.
- [Inkling](https://github.com/JLuethe/a16-inkling-2-mini-base/tree/17aec8a/benchmarks/ceiling) whole-expert replay had zero hits through 128 MiB. The adaptive shortlist missed 38/189 winners. Keep full logits for exact generation.
- [Cohere](https://github.com/JLuethe/cohere-transcribe-2.0-Nano/tree/9c200f3/comparison) archived frontend sample error stayed below 2e-8. Independent split transcription changed one English word and lost and added one Arabic word relative to intact CPU recognition. The archived full model was not run. The public transcript comparison lacks a human reference.
- [GGUF Precision Lab](https://github.com/JLuethe/gguf-precision-lab/tree/cb9c05c) added split and offset checks. The three dense model byte budgets reconciled. Estimated 4096-slot Q8 KV allocations matched the 68 and 59.5 MiB runtime reports for Llama and Qwen2.5.

## Operating limits and failures

The highest recorded reading was **82.6°C** during the Qwen3 CPU reference, 2.77 seconds into the job. The prior reading was 79.1°C. The guard killed the group on the first sample above 80°C and the job was never retried. No Qwen3 DSP inference followed. The summary now includes the triggering sample. The initial build predated peak logging. Sampled monitoring cannot exclude between-sample spikes. Battery power read zero on external power and supply voltage was unavailable. Wall energy cannot be reported.

The guard sampled 102 thermal zones at 0.2-second intervals. No new GPU lockup was observed. No reboot, kernel, firmware, global power profile or security changes were made. The Cascade transfer recovered from two network failures. Its 13 input shards passed digest checks. The retained source, BF16 reference and local V2b file leave about 27.6 GiB available, above the 20 GiB minimum. A second full candidate would breach the reserve. Model weights and machine logs stayed local.

The distro FastRPC loader failed to locate the OEM shell. The existing process-local runtime worked. [The cleanup candidate](patches/cleanup-review.md) removed five unmap errors. A listener teardown message persists. A CLI mock signal test timed out on one core, then passed on three. All 12 CLI tests passed with local token fixtures. The upstream prompt files were absent.

## Upstream and supervision

The extended queue has 71 verified entries out of 72. I02 is partial because the historical lookup interval was never logged. A [359-log audit](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/fc5bc5c/accelerators/HANDOFF-ANALYSIS.md#historical-startup-timing-audit) matched all nine streaming requests and recovered six server phase intervals. A fresh CPU control supplies separate page-touch timings. The original Qwen3 inference objective remains open after the thermal cutoff. The [offline memory check](results/qwen.md#offline-address-space-check) leaves 129.56 MiB at 4096 slots and exceeds the DSP budget by 176.44 MiB at 8192 slots with the default split.

[Seven GitHub checks](results/pr-status.tsv) ran every 30 minutes from 18:20 through 21:20 UTC. [PR 35252](https://github.com/ggml-org/llama.cpp/pull/35252) remained open with one approval. [PR 35275](https://github.com/ggml-org/llama.cpp/pull/35275) remained open. OpenCL 34503, 35161 and 35166 and Vulkan 30821 were merged.

The lab changes were committed and pushed to seven owned GitHub repositories. See the run index for code, commands and evidence. No new upstream PR was filed. The [submission queue](https://github.com/JLuethe/snapdragon-x2-opencl-lab/tree/9789a4d/submissions) keeps argsort, workgroup sizing and the MoE divisor separate. Argsort remains contingent on the first merge.

First supervised step from this checkout is a guard preflight on AC. Run it before deciding whether to attempt any further hardware tests.

```sh
python3 scripts/guard.py --stop-c 75 --seconds 10 --growth-gib 0 -- /usr/bin/true
```

Keep Qwen3 inference paused until the [lower-power plan](results/qwen.md#supervised-recovery-plan) is reviewed. The new optional cutoff passed a simulated replay. All nine guard tests passed. For Qwen4, keep the joint QKV and gate projection unpadded and test independent prompts before live integration. For OpenCL, investigate the remaining Rusticl discovery and libclc differences before larger cases. Keep the previous long-context attention failures supervised. For Cascade, diversify calibration beyond the four synthetic templates before considering V2a. Free additional storage through a separate reviewed cleanup before another full candidate.
