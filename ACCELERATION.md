# Supervised Hexagon and Qwen4 work queue

Use one guarded session at a time. Require external power, 102 valid temperature readings on this machine, start below 58°C, sample every 0.2 seconds and stop at 75°C. Preserve at least 20 GiB of storage. Check memory pressure and journal evidence before advancing. No automatic retries after a device or thermal fault. Keep the FastRPC candidate private.

- [x] **HMX versus HVX** (N092). Inject identical first rows into the same Qwen2.5 query projection, verify their bytes and compare both outputs with CPU FP32 over A/B/A.
- [ ] **Selective DSP precision** (N093). Verify block 26 normalization on its actual residual, compare downstream error and measure paired throughput only if accuracy improves.
- [x] **VTCM profiling** (N094). Capture the grant, reserved space, issued weight DMA extents and overlap across calls. Separate address reuse from physical traffic.
- [x] **Qwen4 layer isolation**. Verify the all-CPU output control and isolate each of four substituted projection tails with paired logits on identical histories.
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

The initial runtime lacked Queue Monitor support and timed out. After supervised approval, the combined FastRPC build completed 28 guarded sessions. [Qwen4 results](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/ebbe1c2/accelerators/THREAD-DRIFT.md#supervised-layer-isolation-and-timing) cover all 16 substitution masks. Each individual layer changed prompt 0. Layers 0, 1 and 3 together were sufficient to change prompts 2 and 3. No subset changed prompt 1 through five tokens.

Four selective splits matched CPU greedy output on all four prompts through 16 tokens. Layers 1 and 3 changed 166 expert sets despite identical generated IDs. These prompts also informed selection. Test unseen histories before claiming general accuracy.

N098 is complete as a short comparison. Across 12 pairs the six-thread CPU delivered 9.87 output tokens/s including prefill and the split delivered 9.21. The split lost 6.64% in aggregate and 1.16% at the paired median. The 15% objective remains open. The two selected CPU projection intervals total roughly 4.4 ms by their individual medians in diagnostic runs. Prioritize decode profiling and larger operations. Keep CPU defaults.

## Matched query precision replay

[Conversion ablation](results/matched-precision.csv) on the two opposite first rows of the saved block 0 query capture. The repeated A checks replay stability. The script verifies the FP32 values at both inputs, reconstructs Q4_K, accumulates products in binary64, then rounds to FP32. It tests four weight conversions and three output storage points against actual HMX output including bias.

The closest of the twelve combinations on each row rounds scale and minimum, rounds the product before subtracting the minimum, rounds the weight, then rounds the projection to FP16 **before** adding bias. This reproduced 1,484 of 1,536 values exactly on each row. Peak residual was 0.00024414. L2 distance to the device fell from 0.01936 with a full-precision replay to 0.000588. Against the high-precision reference the same candidate had error 0.01935. Matching the hardware explains much of its error without improving it.

Rounding only the final weights and storing before bias gave L2 distance 0.02087 to hardware. Distinguish the dequantization steps before attributing this to HMX accumulation. These two inputs share magnitudes. They cannot identify a unique arithmetic implementation. Compare the remaining 52 outputs on unrelated inputs and other layers before changing precision defaults.

Run `local/py/bin/python scripts/matched_precision.py MATCHED_CAPTURE` under isolated-run.sh with the matching Qwen2.5 model. No new DSP workload was used.

The [accumulation screen](results/matched-accumulation.csv) holds that closest weight path and pre-bias rounding fixed. Summing groups of 16–512 products in FP32 left the same mismatch count of 52. Rounding each group's subtotal to FP16 before a wider sum gave 651–694 mismatches for the first fixture. Rounding the running accumulator after each group gave 554–1,272. A single group of 1,536 is the final rounding control. None of these tested accumulation rules resolves the residual. Use scripts/matched_accumulation.py with the same capture.

## Layer sensitivity in CPU replay

[All 28 Qwen2.5 query matrices](results/query-layers.csv) received the same seven test vectors. Row 0 is the synthetic matched lane. Rows 1–3 are recorded block 0 prefill inputs from the persistent session. Rows 4–6 come from block 26 control, prose and code traces. These rows are probes, not each block's natural activation distribution. Use this screen to prioritize hardware captures.

Blocks 4, 21, 1 and 26 had the highest mean staged conversion NMSE on rows 0–3. On the other three probes the four averaged 1.444e−7, versus 6.481e−8 for the remaining blocks. Across all blocks on those three probes, staged error was 7.617e−8. Keeping weights in full precision while retaining the rounded projection lowered it to 5.839e−9. Keeping only the projection in full precision yielded 7.022e−8. The first intervention is more promising in this simulation. It has no measured DSP cost or answer-quality result.

An initial NumPy matrix-product implementation exited with SIGILL before producing data. The failing instruction was not identified. The replacement uses bounded FP64 reductions and OPENBLAS_CORETYPE=ARMV8. Run `local/py/bin/python scripts/query_layers.py PERSISTENT_CAPTURE` with that environment under isolated-run.sh. The CPU replay peaked at 42.4°C.

## Short answers and DSP phase budgets

[Independent answer-key audit](results/semantic-audit.csv) recomputed targets from the 100 archived questions and verified both saved grades. The backends agreed on 99 normalized answers, including 20 shared errors. CPU scored 79 and DSP 80. Both returned only one distinct response to all ten logic questions, getting five right. Both missed nine last-word cases. These are 100 distinct prompts from ten templates. They do not establish free-form semantic quality or validate a new precision mode.

The [phase comparison](results/phase-budget.csv) pairs 24 archived decode measurements with controls by session and input. On the four-slot baselines the median HMX interval was 35.7–35.8% of the last 64-row prefill step, dequantization wait 25.1–25.3%, and DMA wait below 0.5%. These are time fractions. Hardware execution-unit utilization remains unknown. Prioritize the dequantization pipeline ahead of deeper prefill DMA buffering.

Changing the decode ring from four to five slots reduced last-token DMA wait by a paired median 0.184 ms but increased HVX work by 0.253 ms. Median matmul time increased 0.063 ms. Reducing to three slots increased matmul time 0.096 ms. Keep four slots. Separately, treating both DSP waits for CPU work and export/add jobs as entirely removable gives an optimistic median throughput gain of 3.93–4.72% on the two control cohorts. CPU wait time is concurrent and was excluded. This scenario cannot by itself support a 10% speed target.

Run scripts/semantic_audit.py and scripts/phase_budget.py under the guard from the project root. Both use published data only. The first checks labels and all previous grades. The second requires successful matched 128-prompt, 64-output cases and consistent decode counters. It does not add an operation's internal intervals to the enclosing duration.

## Block 0 HMX residuals near FP16 rounding boundaries

Run `local/py/bin/python scripts/half-boundary.py MATCHED_DIRECTORY` under the guard using the matched A/B/A capture and OPENBLAS_CORETYPE=ARMV8. The calculation keeps the staged separate16 weights and sums their products in binary64. For each discrepancy it checks whether the next FP16 value toward the observed output reproduces it after adding bias. The distance is measured from the simulated dot product to that rounding boundary in units of the local spacing between those two FP16 numbers.

On [both signs of the same input](results/half-boundary.csv), 52 of 1,536 outputs differ. Of those, 35 are reachable by one FP16 step and only six by crossing a boundary within 0.10 of a step. Seventeen need more than one step. Flushing subnormal weights to zero increases discrepancies to 199 and quadruples peak error. These results argue against explaining all residuals by tiny final-store perturbations. They do not identify the hardware accumulation rule. The two signs are correlated fixtures. Next capture pre-bias partial sums using the same weights and inputs.
