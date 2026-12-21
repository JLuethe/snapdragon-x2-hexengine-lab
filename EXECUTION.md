# Scaling and precision work register

## Qwen4

- [x] 1. Four-layer prefill smoke.
- [x] 2. Eight-layer prefill smoke.
- [x] 3. Test the compatible projection in every one of 40 main blocks.
- [x] 4. Remove intermediate socket payload copies in the host. The backend still needs staging.
- [x] 5. Reuse the HTP session, weight buffers and graphs across requests.
- [x] 6. Alternate two shared memory slots with ticket checks. Adjacent layers depend on their predecessor and cannot be in flight together.
- [x] 7. Submit HTP before CPU multiplication. Verify the CPU left all reserved rows untouched.
- [x] 8. Test a timing-based choice between 0% and 25% offload.
- [x] 9. Compare query and recurrent projections separately. A four-row tail moves different amounts of data.
- [x] 10. Investigate sparse asynchronous expert dispatch.
- [x] 11. Compare two independently generated 128-token continuations.
- [ ] 12. Establish a repeatable gain over a tuned CPU configuration. Require more than 15% end-to-end.

## Qwen2.5 numerical work

- [x] 13. Reproduce each first mismatch and capture full logits before branching.
- [x] 14. Compute top-100 probability differences.
- [x] 15. Identify the first divergence on a matched diagnostic token.
- [x] 16. Compare the CPU against both DSP paths.
- [x] 17. Isolate multi-token attention error at fixed Q, K and V.
- [x] 18. Separate norm arithmetic from rounded inputs.
- [x] 19. Investigate activation rounding in block 26 using the [existing replay](results/precision.md).
- [x] 20. Compare FP16 and FP32 accumulation with identical inputs.
- [x] 21. Measure CPU KV sensitivity with free generation and compare only equal histories.
- [x] 22. Validate a selective precision path on the expanded suite.
- [x] 23. Build and execute 100 short answer regressions.
- [x] 24. Grade against independent answer keys with a matched CPU baseline.

## HexEngine performance

- [x] 25. Profile DSP operation classes. Per-instruction counters remain unavailable.
- [x] 26. Assess HMX active time and hardware counters.
- [x] 27. Audit VTCM space and ring sizing.
- [x] 28. Measure and reduce DMA stalls.
- [x] 29. Benchmark CPU co-stream affinity.
- [x] 30. Compare mixed, Prime-only and one-cluster placements.
- [x] 31. Evaluate split selection from observed synchronization times.
- [x] 32. Test LM-head prewake and measure inter-device waits.
- [x] 33. Check prefill reuse in a persistent server.
- [ ] 34. Measure sustained generation under the power and thermal guard.

The performance objective is a repeatable 10–20% throughput increase without losing accuracy. A single fast run does not qualify.

## What the checks establish

[Qwen4 implementation, results and reproduction](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/a1242de/accelerators/MULTI.md). The single arithmetic control matched at every depth. With the six-thread control and alternating order, 3/4 continuations matched at depth 40. Hybrid median prefill was 798 ms versus 597 ms for CPU. In the adaptive depth-four counting test the two 128-token outputs shared 56 IDs. Different histories and highly variable page residency prevent any end-to-end gain claim. The previous down-only expert timings make a batch-one split uncompetitive even under ideal overlap.

### First divergent token

[Ten complete comparisons](results/branchpoint.json) use the new prompts from [the ranked suite](RANKED.md). Both Q8 histories reproduced the saved token sequences. The diagnostic recomputes the full vocabulary on each device step from the already populated INT8 accumulator. It checks every recorded generated ID against its logits. No captured logits go to GitHub. Each top100 entry contains the CPU-selected token ID and both probabilities, normalized over the full vocabulary. KL is CPU to device in nats. TV is half the sum of absolute probability differences. The first mismatch index starts at zero.

Median overlap was 95/100 at divergence, median TV 0.0621 and median KL 0.01083. The CPU's median lead over its runner-up was 3.44 probability points and the device's was 1.79. These are deliberately selected disagreements and cannot estimate ordinary per-token error. Changing CPU KV from Q8 to FP16 changed nine of ten continuations. Two histories had already diverged before the device mismatch. Those comparisons are omitted. In the remaining eight, the median Q8 versus FP16 TV was 0.0700. This includes any change of kernel associated with KV type.

### First position and arithmetic controls

The [CPU observer](scripts/trace-cpu.h) uses the archived 64-token control, b12973 CPU with Q8 KV and the first position. The [comparison](results/cpu-dsp.json) reuses [DSP traces](results/precision.md) with zero CPU FFN share. Compare post-bias reshaped QKV before rotation. At position zero RoPE is identity. Relative error is the L2 difference divided by CPU L2. The earliest sampled difference is block-zero attention norm, 0.000196 GEMV and 0.000315 HMX. At block 26 FFN norm those values are 0.000539 and 0.001065. After FFN and residual addition they reach 0.01737 and 0.51677. This localizes amplification in one control history. It does not determine the cause of every free-generation mismatch.

[Isolated CPU simulations](results/isolated.json) hold inputs fixed. The 64th query in block zero uses 12 query heads, two KV heads and split-half RoPE with base 1,000,000. Symmetric simulated Q8 blocks of 32 changed the attention output by 13.28% relative L2 for keys alone, 0.83% for values alone and 13.31% together. Rounding all inputs to FP16 changed the result by 0.29%. Sequential FP16 summation overflowed before scaling. Scaling the query first avoided overflow, with 5.00% relative difference from FP32 summation on the same rounded inputs. Actual DSP reduction order and accumulation were not measured. RMS replays at blocks 0 and 26 reproduce the CPU to within 1e-7 relative. Rounding only the RMS input to half changes output by at most 0.023% in these two examples.

### Answer key

[Scored responses](results/answers.json) use ten generated examples per template. Both implementations get the same tokenized user request and generate greedily up to ten tokens. The checker allows case, whitespace and one final period or exclamation mark. HexEngine scored 80/100, CPU 79/100. Raw decoded text agreed on 99/100. Only parity example 24 changed grade. Both engines frequently failed the last-word and unit-conversion templates. This is a short, closed-answer regression suite with correlated examples and some ambiguous wording. It cannot grade open-ended writing or stand in for broad model quality.

### Selective precision experiment

The [private rescoring patch](patches/selective.patch) retains INT8 weights. For full-head greedy generation it recomputes logits within 0.25 of the winning logit with the original FP32 hidden activation and FP32 accumulation. The caller still receives the original logit for the selected token. [All 640 decisions](results/selective.json) were unchanged, including 69 with multiple contenders. This rules out a benefit from this specific activation correction on these histories. It leaves earlier layers and head weight error unresolved.

### Persistent generation and co-streaming

[Telemetry](results/stream.json) covers 17 fresh processes, each serving the same four consecutive 128-token prompts in one server session. All 68 greedy continuations matched 64 CPU IDs each. Arithmetic, JSON, Arabic and Chinese were chosen as known matching controls. Host telemetry printing was enabled for the server. Exclude it from any general accuracy claim.

| Placement or change | Round A | Round B | Round C |
|---|---:|---:|---:|
| Mixed 12 threads, 1,792 FFN rows | 128.36 | 149.80 | 142.98 |
| Prime clusters only | 117.19 | skipped | 147.28 |
| One Prime cluster | 131.47 | 137.96 | 137.03 |
| Wake LM head 100 µs early | 139.95 | 144.01 | 143.36 |
| Mixed, 1,280 rows | 144.81 | 143.67 | 143.55 |
| Mixed, 2,048 rows | 146.92 | 141.23 | 139.68 |

Values are medians of four engine-reported rates in tokens/s. Round B Prime was refused at 59.4 °C before launch. No retry. The [retrospective session selector](results/stream-policy.json) chooses the smaller CPU share using rounds A and B. In C, median DSP wait per token dropped from 0.280 to 0.0335 ms, but last-token DMA wait increased from 0.269 to 0.389 ms. Rate improved just 0.39%. The device image depends on the split, so switching requires a new session.

The control has 56 synchronizations per token. Median export and add time was 0.052 ms per token. Last-token DSP matmul took 4.09 ms, attention 0.43 ms. The last 64-row prefill step took 18.77 ms, including 12.11 ms matmul, 4.73 ms dequantization wait and 6.67 ms reported HMX time. These intervals nest. The ratio of HMX time to step time is 35.5%. No hardware occupancy counter was available. The control phase medians also give the following breakdown by operation class. The two columns describe different token counts. No individual layer timing is inferred from the aggregates.

| Operation class | Last prefill step, 64 rows (ms) | Last decode step, one row (ms) |
|---|---:|---:|
| Normalization | 0.356 | 0.0405 |
| Matmul | 12.1075 | 4.0875 |
| Attention | 2.6525 | 0.4325 |
| SwiGLU | 3.246 | 0.076 |
| Quantization | unavailable | 0.232 |

Direct DMA wait is a small part of the observed 18.77 ms prefill step. The largest recorded waits there occur during dequantization. Prioritize that path before further prefill ring tuning.

[Eight requests in one process](results/burst.json) used the smaller CPU share. All 512 greedy IDs matched the saved CPU responses. Total reported generation time gave 143.29 tokens/s, or 132.10 tokens/s with reported prefill included. Sampled peak was 64.3 °C. This verifies reuse across a short burst. Sustained thermal equilibrium and a single long continuation remain untested.

### VTCM and DMA

The [host-only chunk model](results/ring.json) uses the actual split decode manifest. The control reserves 8 MiB of VTCM with a four-slot ring and a separate two-slot prefill layout that reuses memory. The status field reports slot size in truncated 64 KiB units. Its 832 KiB label and the three measured chunk counts constrain the likely decode slot to 888 or 892 KiB. The model conservatively repartitions those bytes without assuming the unused remainder is available. Three slots predict 700 chunks for the default split. The isolated [DSP build](scripts/ring-build.sh) changes only the decode ring count. It checked the binary architecture, unchanged imports, host and sampler binaries. The two-token smoke matched the CPU and reported three slots, 700 chunks, 633 MiB transferred per step.

Across [three matched pairs](results/ring-pairs.json), reducing the ring to three slots increased median last-token DMA wait from 0.2805 to 0.4085 ms. Pooled median decode moved from 147.63 to 147.69 tokens/s. The per-session candidate medians were 149.32, 147.69 and 139.25. All 24 outputs matched. Reducing chunk count alone failed to improve overall performance.

The [five-slot pairs](results/five-pairs.json) tested the opposite direction with a separate validated library. The probe matched its two CPU IDs and reported 1,092 chunks per step. **Median last-token DMA wait fell 64.6%** from 0.2835 to 0.1005 ms. Median HVX time rose from 3.758 to 4.0145 ms. Median matmul time increased from 4.0545 to 4.120 ms. Pooled throughput went from 143.65 to 146.24 tokens/s, but five slots won only one of three paired session medians. All 24 responses matched the CPU. Keep the original four slots. A follow-up should separate the cost of additional HVX jobs from the benefit of looking ahead further in the DMA queue.

### Temperature checkpoint

The [guard checkpoint](results/thermal-checkpoint.json) records both interrupted configurations. The longer 24-request workload started at 51.7 °C on external power. The lab guard sampled 72.5 °C at 10.81 seconds and stopped it at the 72 °C cutoff. It had emitted 21 telemetry blocks. Discard the unfinished run for accuracy and throughput purposes. No retry. The 1,536-token option has been removed from the runner. The validated 512-token burst is the largest completed continuous workload of this sweep. System limits, firmware and kernel are unchanged.

### Reproduction and limits

Use the pinned local trees, model image, library environment and FastRPC candidate from [the ranked tests](RANKED.md). No system install is involved. All paths are relative to this lab. Keep each session directory unique. Review a smoke result before advancing and stop on any hardware or thermal failure. The preflight requires AC, all sensors, below 58 °C and a 20 GiB reserve in addition to the requested growth. Scripts with their own guard calls should run directly. Run standalone builds and numerical replay inside the guard. These commands assume a fresh results directory and the archived controls.

```bash
bounded() {
    python3 scripts/guard.py --stop-c 72 --seconds 140 --growth-gib 1 -- taskset -c 0 "$@"
}
export OPENBLAS_NUM_THREADS=1
bounded bash scripts/fork-build.sh
bash scripts/branchpoint.sh harbor
bash scripts/branchpoint.sh puzzle editor lesson budget letter types weather unit museum
bash scripts/trace-cpu.sh
bounded local/py/bin/python scripts/trace-compare.py
bounded local/py/bin/python scripts/isolated.py
bash scripts/answers.sh 0
bash scripts/answers.sh {1..9}
bash scripts/answer-cpu.sh build 0
bash scripts/answer-cpu.sh {1..9}
python3 scripts/accuracy-summary.py
bash scripts/selective.sh build
bash scripts/selective.sh harbor
bash scripts/selective.sh puzzle editor lesson budget letter types weather unit museum
python3 scripts/selective-summary.py
bash scripts/profile-stream.sh build
bash scripts/profile-stream.sh a-mixed
bash scripts/profile-stream.sh a-prime a-six a-wake a-small a-large
bash scripts/profile-stream.sh b-large b-small b-wake b-six b-mixed
bash scripts/profile-stream.sh c-wake c-prime c-large c-mixed c-six c-small
bash scripts/profile-stream.sh sustained-burst
bounded bash scripts/ring-plan.sh
python3 scripts/ring.py
bounded bash scripts/ring-build.sh
bash scripts/profile-stream.sh ring-smoke
bash scripts/profile-stream.sh r1-mixed r1-three r2-three r2-mixed r3-mixed r3-three
bounded bash scripts/ring-build.sh 5
bash scripts/profile-stream.sh ring-probe
bash scripts/profile-stream.sh f1-mixed f1-five f2-five f2-mixed f3-mixed f3-five
python3 scripts/profile-summary.py
python3 scripts/stream-policy.py
python3 -m unittest discover -s scripts -p 'test_*.py'
```

The reproduced sequence omits the refused B Prime launch. Early sessions used four seconds between launches. This first sweep increased the pause to twelve seconds. The final runner uses sixteen seconds and a 68 °C cutoff. The underlying binaries, full logits, raw journals and locally generated long responses remain private.
