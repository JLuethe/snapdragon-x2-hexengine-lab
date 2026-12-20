# Additional unattended work for the Snapdragon X2

These tasks extend the original overnight list. Each checkbox names a result someone can inspect. Check it only after recording the artifact and its validation. This is a planning index. Keep implementation and results in the project named in each section.

## Execution order

Start with A and B. Continue with C through F for HexEngine. If the SDK, models or hardware prevent progress, move directly to G and H for Cascade V2. Use I through L for remaining time. Within a section, skip blocked tasks and record the missing input. Do not fill time by repeating identical runs.

Allow bounded DSP smoke tests and small GPU checks after validation. Keep unstable long-context GPU tests, firmware changes and hardware recovery supervised. Run one heavy job at a time. Keep 20 GiB free after allowing for temporary outputs. Start below 58°C and stop at 80°C to leave headroom below 90°C. Do not automatically retry after a stop. Use the guard for a single foreground job, supplying a conservative peak growth estimate and the actual output filesystem. For example, run `python3 scripts/guard.py --seconds 10 --growth-gib 0 -- /usr/bin/true` for a preflight. It samples thermal zones, power and disk space every 0.2 seconds while running. Sampling cannot enforce a hard ceiling during rapid changes or a driver hang. Stop heavy work on loss of external power, missing thermal telemetry or a thermal cutoff. Continue lightweight analysis only when conditions permit. Leave publication and upstream submissions for review.

## A. Recover useful evidence from interrupted CPU sweeps · OpenCL lab

The [previous sweeps](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/main/OVERNIGHT.md) stopped after 13 and 35 of 82 runs. The first hit 95.4°C. The second coincided with a ten-minute timeout. Neither completed the reverse pass.

- [x] A01 Reconstruct the expected run order and export missing, duplicate and completed run IDs for each sweep.
- [x] A02 Identify matched configurations within each power and CPU quota setting. Keep unmatched rows out of speed rankings.
- [x] A03 Plot elapsed time, temperature and prompt throughput together to expose run-order effects.
- [x] A04 Reconstruct the last successful sample and first incomplete sample in each log with timestamps.
- [x] A05 Estimate time budgets by prompt length using completed runs. Mark estimates outside the observed range.
- [x] A06 Generate a short, interleaved forward/reverse schedule that gets each pair before moving to a larger context.

## B. Make interruptions recoverable · Shared runner tests

- [x] B01 Replay synthetic timeout, thermal, power-loss and child-process failures and assert distinct exit reasons.
- [x] B02 Interrupt a dummy worker mid-write and confirm that the last valid result stays readable.
- [x] B03 Resume a synthetic queue twice and verify that completed run IDs are never duplicated.
- [x] B04 Simulate a changed model hash, binary or CPU affinity and verify that stale checkpoints are rejected.
- [x] B05 Test the free-space check with sparse mock files and include temporary conversion space in its estimate.
- [x] B06 Make a dummy worker spawn a child, trigger its timeout and verify that the runner cleans up only its own processes.

## C. Reproducible builds · HexEngine lab

- [x] C01 Rebuild the pinned revision in two clean directories and compare file hashes and ELF build IDs.
- [x] C02 Identify timestamps or absolute paths behind any binary differences and document reproducible build flags.
- [x] C03 Extract host and DSP ELF architecture, required libraries and unresolved symbols without loading the binaries.
- [x] C04 Compare SDK headers and linked library versions against the working QVAC build and list mismatches.
- [x] C05 Build a host-only test target for GGUF metadata parsing that needs no FastRPC device.
- [x] C06 Run the host-only tests from a fresh checkout using the documented commands and record missing prerequisites.

## D. Tokenization and scoring · HexEngine lab

- [x] D01 Create golden fixtures for leading spaces, tabs, repeated newlines, emoji and combining characters.
- [x] D02 Compare token IDs with and without automatic BOS insertion and flag double insertion.
- [x] D03 Compare raw prompts with chat-template rendering and save the first mismatching byte and token index.
- [x] D04 Verify scoring boundaries with a tiny hand-calculated next-token probability table.
- [x] D05 Test perplexity aggregation on unequal chunk lengths and verify weighting by scored tokens.
- [x] D06 Check that padding, masked positions and empty scoring windows cannot silently change the denominator.

## E. Find the cause of numerical drift · HexEngine lab

- [x] E01 Build a CPU replay fixture that changes exactly one intermediate tensor and locates the injected difference.
- [x] E02 Compare serial, pairwise and vector-style accumulation on identical FP16 inputs against a float64 reference.
- [x] E03 Test RMSNorm on near-zero inputs and several epsilon values. Record absolute and relative errors separately.
- [x] E04 Compare RoPE tables at positions immediately before and after 2K, 4K, 8K and 16K boundaries.
- [x] E05 Evaluate tiled softmax on extreme logits and partially masked rows. Check finite outputs and row sums.
- [x] E06 Group token flips by the CPU gap between first and second logits to separate close decisions from large discrepancies.

## F. Explain performance before changing kernels · HexEngine lab

- [x] F01 Count bytes read for attention, feed-forward and vocabulary weights from real GGUF metadata.
- [x] F02 Estimate KV traffic per generated token at 512, 2K, 4K and 8K using actual KV head counts.
- [x] F03 Model overlapping CPU and DSP execution with a shared memory bandwidth limit. Label predictions as estimates.
- [x] F04 Calculate the CPU work share at which either processor would wait for the other across a range of assumed rates.
- [x] F05 Simulate tail tiles for layer dimensions that do not divide evenly into the selected block size.
- [x] F06 Build a per-model table of context limits under different DSP memory reservations and compare with published examples.

## G. Protect the V1 control during V2 conversion · Cascade 3

- [x] G01 Audit candidate source files for original precision and flag any conversion that would requantize existing low-bit weights.
- [x] G02 Produce a dry-run map assigning every tensor to a conversion rule. Fail on missing or overlapping assignments.
- [x] G03 Verify the expected 118 shared quantized tensors against the actual inventory and explain any difference.
- [x] G04 Test the V2b conversion on a small representative expert slice before allocating a full output.
- [x] G05 Hash unchanged tensor payloads independently of their file offsets so a repacked file can be verified.
- [x] G06 Simulate an interrupted conversion in scratch storage and verify that V1 and incomplete V2 outputs cannot be confused.

## H. Decide whether calibration is worth it · Cascade 3

- [x] H01 Define separate calibration and evaluation splits and check for duplicate passages across both.
- [x] H02 Count routed expert activations by layer from CPU traces and list experts with no calibration coverage.
- [x] H03 Compare reconstruction error on frequently and rarely selected experts using matched source slices.
- [x] H04 Compare IQ4_NL and Q5_0 down projections on the same saved activations before producing V2c.
- [x] H05 Bootstrap paired differences in per-document loss and report uncertainty for each available candidate.
- [x] H06 Produce a decision table for V1, V2b, V2a and V2c with missing evidence explicit and no ranking for untested models.

## I. Explain handoff costs · Qwen4

- [x] I01 Recover the exact settings behind the historical 54.2/18.0 result and label it as selective projection placement.
- [ ] I02 Separate lookup-file startup, model loading, prompt processing and first-token latency in existing traces.
  - Partial. The original server did not time the lookup separately. A [new CPU trace](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/5197473/accelerators/HANDOFF-ANALYSIS.md) separates all four phases with different loader settings.
- [x] I03 Fit a break-even prompt length for CPU versus NPU handoff from matched fresh-document runs only.
- [x] I04 Replay mixed fresh and cached requests to estimate how often handoff helps an interactive session.
- [x] I05 Model draft acceptance by position and calculate verified tokens per draft invocation from existing logs.
- [x] I06 Generate a comparison matrix that varies placement independently of prompt length, generation length and quantization.

## J. Explain decode overhead · Inkling

- [x] J01 Compute per-token active expert bytes from routing traces instead of using the full model size.
- [x] J02 Measure consecutive-token expert overlap against a shuffled routing control.
- [x] J03 Simulate bounded expert caches and report the maximum avoidable reads at each capacity.
- [x] J04 Quantify vocabulary shortlist misses separately for punctuation, numbers, code and ordinary prose.
- [x] J05 Compare fixed and confidence-dependent shortlist sizes on the same saved logits.
- [x] J06 Estimate how much time candidate selection can consume before it cancels the projected memory savings.

## K. Test transcript reliability · Cohere Transcribe Nano

- [x] K01 Generate deterministic silence, impulse and sine-wave fixtures with known sample counts.
- [x] K02 Verify stereo downmix and 16 kHz resampling against a reference and record maximum sample error.
- [x] K03 Compare log-Mel frames at clip boundaries and detect one-frame padding shifts.
- [x] K04 Split public recordings across word boundaries and count missing or repeated words after stitching.
- [x] K05 Report original and normalized word error rates with explicit rules for numbers, punctuation and casing.
- [x] K06 Separate model startup from steady-state transcription time for short clips and long recordings.

## L. Keep results comparable · GGUF Precision Lab and reporting

- [x] L01 Test split GGUF discovery with missing, reordered and duplicated shards using tiny fixtures.
- [x] L02 Cross-check predicted tensor sizes against real payload offsets and account for alignment padding.
- [x] L03 Reject comparisons that mix request latency with benchmark throughput or cold samples with warm samples.
- [x] L04 Add a regression fixture where the fastest run fails accuracy and verify that it cannot win the leaderboard.
- [x] L05 Rebuild a report from saved inputs twice and compare output after normalizing generation timestamps.
- [x] L06 Produce a morning handoff listing completed artifacts, failed checks, blocked inputs, remaining storage and the first supervised command.

## Morning handoff

For each attempted ID record the owning repository, revision, command, elapsed time, result, artifact path and next action. Separate measured results, estimates and upstream claims. Keep machine-specific paths and private inputs out of public reports.
