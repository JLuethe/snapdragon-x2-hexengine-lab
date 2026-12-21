# Snapdragon X2 overnight queue · December 20–21, 2026

This plan expands the [42 open objectives](X2-120.md) into 120 work items. N numbers belong only to this plan. Parent numbers refer to the original tracker. Planning does not launch any jobs. The first four groups are the priority. Start N111 at the beginning of the session. Run N117–N120 at checkpoints and before stopping. Finish a reproducible result before moving to a new optimization. This is a queue for multiple sessions if necessary.

## Operating rules

Use snapdragon-x2-hexengine-lab/scripts/guard.py for workloads. Require AC, valid telemetry, starting temperature below 58°C and readings every 0.2 s. Use a conservative 75°C stop for unattended runs and never exceed the 80°C cutoff. Budget peak temporary and output space above the 20 GiB floor. Run one heavy job at a time. Never retry a thermal or hardware failure automatically. Preserve evidence, stop hardware work on instability and continue independent analysis only when safe. Keep known lockup cases, long GPU contexts and previously failed thermal configurations out of the queue. No kernel, firmware, reboot, new model downloads or automatic cleanup. Do not restore BF16 or the original Q4_K_M tonight. Keep existing builds and defaults intact.

Use a separate run directory per experiment. Record revision, model digest, prompt ID, backend, thread placement, settings, warmups, prompt and generation rates, numerical errors, peak temperature and exit status. Checkpoint after each case. Separate smoke tests, simulations, short measurements and end-to-end results. For timing use a warmup then alternating paired controls. Report the median and spread. Do not promote a variant with worse correctness. If a dependency fails, record it and take the next independent item.

## 1. Fix post-cleanup dependencies · all projects
- [x] N001 Audit every remaining reference to both deleted GGUFs in executable scripts.
- [x] N002 Add an explicit Cascade model argument to cpu.sh and test path quoting.
- [x] N003 Add model selection to expert-bench.sh and verify the requested tensor types.
- [x] N004 Update expert-placement.sh to reject missing expert tensors before device setup.
- [x] N005 Add a path override and shape validation to large-htp.sh.
- [x] N006 Update layout-models.sh to expose the selected model and expert placement.
- [x] N007 Check scripts/serve.sh with an explicit V2a override while retaining its documented baseline.
- [x] N008 Test missing files, symlinks, spaces in paths and incomplete model shards with fixtures.
- [x] N009 Give V2a its own result label and forbid automatic substitution in Q4_K_M comparisons.
- [x] N010 Produce a dry-run manifest of runnable tests, required files and expected peak storage.

## 2. Cascade V2a and Inkling routing · parents 71, 76, 79, 80
- [x] N011 Confirm the persistent V2a path, metadata and tensors against its saved receipt.
- [x] N012 Run a bounded CPU-only V2a greedy smoke test with a known short prompt.
- [ ] N013 Compare V2a output with prior saved tokens for the same build and settings.
- [x] N014 Check V1, V2b, V3 and V4 availability without regenerating weights.
- [x] N015 Capture a short fresh Cascade V2a routing history after the smoke test.
- [x] N016 Capture a comparable Inkling Q4_K_M history with the same text.
- [x] N017 Capture a Qwen4 IQ4_XS history separately if the RAM budget permits.
- [x] N018 Split traces by conversation before tuning predictions and reserve unseen prompts.
- [x] N019 Measure reuse by layer and token distance with a frequency-only baseline.
- [x] N020 Publish a per-model routing summary with sample counts and prediction errors.

## 3. Turn routing into measured speed · parents 76, 79, 80
- [x] N021 Replay the existing predictor against the held-out traces without reading future routes.
- [x] N022 Compare prediction horizons of one, two and four tokens.
- [x] N023 Measure precision, coverage and wasted bytes at three confidence thresholds.
- [x] N024 Implement bounded prefetch offsets with arena and last-row checks.
- [x] N025 Sweep prefetch distance independently of the previous 1, 4 and 16 line sweep.
- [x] N026 Compare static, weighted and dynamic assignments with the same pinned workers.
- [x] N027 Check all logits with prefetch disabled and enabled on a short independent prompt.
- [x] N028 Compare no hints against the strongest candidate on 128 generated tokens if exact.
- [x] N029 Collect available stall, cycle and cache events and flag multiplexed counters.
- [x] N030 Report whether the candidate beats generic routing beyond run-to-run variability.

## 4. HexEngine precision · parents 54–60
- [x] N031 Recompute residual errors separately for GEMV and HMX in the saved block 26 traces.
- [x] N032 Replay quantization on gate, up and down inputs independently.
- [x] N033 Separate quantization scale error from rounding and clipping effects.
- [x] N034 Find the earliest recorded layer where the predicted winner changes.
- [x] N035 Compare top-100 probability mass and rank changes at the first differing token.
- [x] N036 Prototype selective FP32 down accumulation in the CPU replay.
- [x] N037 Compare key-only, value-only and combined FP16 storage against the byte cache.
- [x] N038 Calculate extra KV memory for each tested layer count and context length.
- [x] N039 Add small deterministic fixtures for zero scales, ties and extreme activations.
- [x] N040 Rank changes by error reduction per added byte and select one for a device probe.

## 5. Qwen4 asynchronous inference · parents 34, 35, 37–40
- [x] N041 Draw the measured dependency chain for one token and distinguish waits from compute.
- [x] N042 Instrument enqueue, copy, dispatch, completion and consumption timestamps.
- [x] N043 Detect host pointer import support and explicitly report staged operation if absent.
- [x] N044 Count avoidable copies per layer and validate input buffer ownership.
- [x] N045 Unit-test two-slot reuse with alternating token IDs and poisoned old buffers.
- [x] N046 Mock delayed, failed and out-of-order completions and check error propagation.
- [x] N047 Schedule independent shared-expert work alongside routed CPU work in a replay.
- [x] N048 Identify which attention steps depend on completed expert output and disallow stale reads.
- [x] N049 Compare a simulated layer pipeline against measured serial latencies on held-out prompts.
- [x] N050 Implement a CPU-only decision when predicted savings do not cover copy and wait costs.

## 6. ARM SME and Oryon · parents 41, 45, 47–50
- [x] N051 Profile upstream packing time separately from steady-state matrix multiplication.
- [x] N052 Tabulate matrix shapes for prompt and single-token generation on retained models.
- [x] N053 Compare packed byte traffic and reuse for upstream repacking and the SME candidate.
- [x] N054 Measure active ZA tile occupancy for common shapes and tail rows.
- [x] N055 Add IQ4_NL reference vectors with negative and zero scales.
- [x] N056 Extend IQ4_XS tests to odd tails and non-contiguous strides.
- [x] N057 Prototype separate prompt and decode dispatch paths with an upstream fallback.
- [x] N058 Fit a shape selector on training shapes and evaluate withheld shapes.
- [x] N059 Build the best passing candidate in an isolated runtime with an opt-in flag.
- [x] N060 Compare against upstream repacking under matching cores, threads and prompts.

## 7. OpenCL engineering · parents 62, 63, 66, 68–70
- [x] N061 Inventory remaining hard-coded subgroup widths and map each to its host launcher.
- [x] N062 Add simulated tests for incomplete subgroups and nonuniform row tails.
- [x] N063 Check integer dot paths against scalar Q4 and Q8 references.
- [x] N064 Detect whether actual instruction counters are available before claiming utilization.
- [x] N065 Prove Q, K and V share input identity, normalization and quantization requirements.
- [x] N066 Add packed buffer lifetime tracking and invalidate on new input or shape.
- [x] N067 Test stale input, aliased output and out-of-order queue failure cases.
- [x] N068 Replace one redundant wait with explicit dependencies in an isolated backend.
- [x] N069 Audit CPU reads, buffer recycling and cross-backend synchronization before launch.
- [x] N070 Prepare identical short CPU, Vulkan and OpenCL inputs and correctness thresholds.

## 8. Vulkan and bounded GPU validation · parents 18, 19, 69, 70
- [x] N071 Re-rank prior Vulkan failures by layer, logit margin and operation.
- [x] N072 Compare attention-only, feed-forward-only and combined FP32 failure sets.
- [x] N073 Select a small precision mask on training cases and hold back independent prompts.
- [x] N074 Verify the CPU handoff harness restores positions and state consistently.
- [x] N075 Validate the selected mask on a previously stable small model and short prompt.
- [ ] N076 Check whether each retained Qwen4 projection actually uses the requested precision.
- [ ] N077 Repeat the dispatch audit on Cascade V2a and document differences from Q4_K_M.
- [x] N078 Estimate per-backend peak memory and reject full-model jobs that exceed headroom.
- [x] N079 If stable, compare one bounded projection per backend with transfers included.
- [x] N080 Prepare supervised full-model and resident-attention reproductions without launching them.

## 9. Speculative decoding · parents 81, 87–89
- [x] N081 Inventory available MTP, DFlash and n-gram candidates by target architecture.
- [x] N082 Check tokenizer fingerprints, special IDs, vocabulary ordering and chat templates.
- [x] N083 Check required recurrent state and cache rollback support for each pairing.
- [x] N084 Reduce the previous token-55 snapshot mismatch to a minimal offline regression.
- [x] N085 Verify rollback after rejection at the first, middle and final proposal position.
- [x] N086 Replay acceptance by prose, code and reasoning on unseen examples.
- [x] N087 Estimate break-even depth from measured draft and verification times.
- [x] N088 Prototype CPU draft and GPU verification scheduling with simulated latency.
- [x] N089 Prototype NPU draft and CPU verification with cancellation and backpressure.
- [x] N090 Compare parallel draft policies in simulation, recording duplicated work and memory.

## 10. Guarded device probes · parents 35, 39, 40, 54–60, 68, 70
- [x] N091 Confirm clean device initialization and shutdown on a previously stable small fixture.
- [x] N092 If supported, measure one identical operation on HMX and HVX with matched inputs.
- [x] N093 Compare one selective-precision DSP operation with its CPU reference.
- [x] N094 Trace VTCM allocation high-water marks and reuse across two short calls.
- [x] N095 Check persistent DSP program state using different consecutive inputs.
- [x] N096 Validate the accuracy, balanced and performance presets against identical saved tokens.
- [x] N097 Run a bounded changing-route projection through the Qwen4 queue after mock tests.
- [x] N098 Only after correctness passes, compare short end-to-end Qwen4 CPU and split runs if memory permits.
- [x] N099 Check OpenCL event chaining on a previously stable operation against synchronous output.
- [x] N100 Report device gaps separately from CPU replays, including every skipped test and reason.

## 11. Unified launcher and efficiency · parents 97, 99, 100, 105–107
- [x] N101 Build a registry keyed by model digest, backend revision, shape and hardware.
- [x] N102 Add separate prompt and generation recommendations with accuracy requirements.
- [x] N103 Include measured handoff cost when estimating mixed-backend latency.
- [x] N104 Reject unvalidated model and backend combinations and explain the decision.
- [x] N105 Test CPU fallback for missing libraries and initialization errors before work starts.
- [x] N106 Ensure thermal, power, telemetry and hardware faults cannot trigger an automatic retry.
- [x] N107 Compare short sustained CPU runs at previously safe worker counts and utilization caps.
- [x] N108 Validate meter ingestion against missing samples, clock drift and charging-state changes.
- [x] N109 Calculate joules per token only if a calibrated synchronized power trace exists.
- [x] N110 Generate a leaderboard with missing power values left blank and accuracy shown alongside speed.

## 12. Upstream and morning handoff · parent 112 and cross-project checks
- [x] N111 Check llama.cpp #35252 and HexEngine #2 every 30 minutes while actively working.
- [x] N112 Capture actionable reviewer feedback and record a response plan.
- [x] N113 Recheck argsort patch context on current upstream and rerun its minimal reproducer.
- [ ] N114 Submit the approved argsort change only after #35252 merges and contribution conditions hold.
- [x] N115 Revalidate MoE zero division, uniform workgroup and subgroup candidates separately.
- [x] N116 Run the compatibility suite against extracted sources and verify drift detection.
- [x] N117 Review diffs for sensitive data, model files, build outputs and unrelated edits.
- [x] N118 Commit and push reviewed changes only in the previously authorized project repositories.
- [x] N119 Update the original 42 open objectives only where completion has supporting evidence.
- [x] N120 Write the morning report with paired timings, accuracy, failures, peaks, free space, PRs and next steps.

## Hold for supervision or external equipment

Do not run previously unstable GPU attention, long-context GPU trials, earlier thermal failures, firmware or kernel changes. Stop on a device fault. Full validation of energy rankings requires a verified meter. BF16-dependent quantization needs a separate restore decision. Do not count preparation or simulated results as completed hardware work.

[Qwen4 results](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/ebbe1c2/accelerators/THREAD-DRIFT.md#supervised-layer-isolation-and-timing) cover changing expert sets and paired 16-token inference on four arithmetic prompts. The speed target remains open.
