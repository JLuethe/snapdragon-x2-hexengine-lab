# Supervised Hexagon and Qwen4 work queue

Use one guarded session at a time. Require external power, 102 valid temperature readings on this machine, start below 58°C, sample every 0.2 seconds and stop at 75°C. Preserve at least 20 GiB of storage. Check memory pressure and journal evidence before advancing. No automatic retries after a device or thermal fault. Keep the FastRPC candidate private.

- [x] **HMX versus HVX** (N092). Inject identical first rows into the same Qwen2.5 query projection, verify their bytes and compare both outputs with CPU FP32 over A/B/A.
- [ ] **Selective DSP precision** (N093). Verify block 26 normalization on its actual residual, compare downstream error and measure paired throughput only if accuracy improves.
- [x] **VTCM profiling** (N094). Capture the grant, reserved space, issued weight DMA extents and overlap across calls. Separate address reuse from physical traffic.
- [ ] **Qwen4 layer isolation**. Verify the all-CPU output control and isolate each of four substituted projection tails with paired logits on identical histories.
- [ ] **Qwen4 asynchronous execution** (N098). Require passing accuracy on changing routes and independent generation before timing alternating end-to-end runs. Target at least 15% faster generation than the optimized CPU under matched conditions.

The first three tasks use the [trace builds](results/trace-preflight.md). The Qwen4 implementation belongs in its [own project](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/a65026a/accelerators/THREAD-DRIFT.md). Record measurements separately from target attainment.

## Qwen2.5 measurements

Four supervised sessions used the private FastRPC last-close candidate, matched host and skeleton builds, a 64-token control and first-ID substitution A/B/A. All four exited cleanly with verified module paths and ordered close journals. No throughput comparison uses instrumented timings.

- [Query projection](results/live-matched.csv). Both paths received the same 1,536 FP32 values on the first row, representable in the activation formats. The second input negated the first. PC 0 was checked byte for byte. For PC 1, peak absolute error against a CPU projection including bias was 0.00000191 for HVX GEMV and 0.005168 for HMX. CPU-normalized squared errors were about 1e−14 and 3.18–3.62e−8 respectively. The full batches differ (one versus 64 rows). The measurement includes differing weight paths. This does not isolate accumulation alone. Peak 37.0°C.
- [Block 26](results/live-selective.csv). All 4,608 sampled prefill values at PC 292 matched the CPU target with group rounding and FP16 storage. This is a quantized target. L2 distance to the unrounded reference was 2.39–2.41. A [second capture](results/live-residual.csv) showed that substituting the CPU normalization for the measured prefill input left subsequent PC 296 replay errors unchanged (L2 0.0714 and 0.1102). The remaining discrepancy occurs later or in the replay assumptions. No model-level recovery or throughput gain established. Peaks 44.0°C and 40.3°C.
- [Weight transfers](results/live-ring.csv). VTCM grant 8,388,608 bytes. Decode reserved through byte offset 8,388,608 and prefill through 7,847,936. Distinct weight destinations covered 1,916,928 and 909,312 bytes respectively, with complete overlap across consecutive inputs at each PC and phase. At PC 1 six chunks reused two decode slots and five chunks reused prefill slots three times. The highest exclusive DMA ends were 7,804,928 and 7,819,264. These counters cannot establish cache hits or physical traffic. A shell expansion error interrupted the first offline comparison. A separate script verified all 12 captures byte-identical to the prior reference without another launch. Peak 37.0°C.

### Does selective rounding help downstream?

The [control comparison](results/live-block26.csv) checked byte equality of the archived and live GEMV reference at all three points, and identical HMX incoming residuals at PC 291. Relative to GEMV, HMX normalization L2 distance increased from 0.083 to 2.417, while the block output distance dropped from 301.025 to 135.189 (55.1% lower). This is one independent first row. The repeated A is not independent. [Offline verifier](scripts/live-block26.py). GEMV agreement is a diagnostic, not an answer-quality score. Longer accuracy and paired throughput tests remain open.

## Qwen4 checkpoint

The [layer isolation run](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/6d577c9/accelerators/THREAD-DRIFT.md#supervised-queue-preflight) stopped on response timeouts. The private HexEngine library lacked the Qwen4 Queue Monitor changes. Five CPU score arrays matched before the stop. No complete mask-zero comparison, individual layer attribution or speed result. A combined private build and launcher checks passed offline. Supervised device validation is next. Do not count the 15% target as achieved.
