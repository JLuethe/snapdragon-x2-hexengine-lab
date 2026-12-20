# Overnight evidence index

The table groups IDs that share an experiment. Times are guarded wall times where retained. A dash means no independent elapsed time was saved. The entries describe payloads for scripts/guard.py. Apply the limits in OVERNIGHT-BACKLOG.md to every reproduction. See the linked artifacts for parameters. All local paths below are relative to the owning checkout. For this lab, hashes identify the published measurement commits.

| IDs | Repository and revision | Payload or entry point | Seconds | Artifact and result | Next use |
|---|---|---|---:|---|---|
| A01–A06 | OpenCL 461c696 | recover_sweeps.py | – | [Recovery](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/461c696/OVERNIGHT.md) found zero complete pairs | Use the shorter interleaved schedule under supervision |
| B01–B06 | HexEngine d53a4bf | python3 scripts/test_guard.py -v | 1.01 | [Guard tests](scripts/test_guard.py) exercise process cleanup, limits and checkpoints | Retain strict thresholds |
| C01–C04 | HexEngine d53a4bf | scripts/build.sh and scripts/inspect.sh | 35.22 and 0.20 | [ELF and SDK](results/build.md) matched after prefix normalization | Preserve the linked runtime prefix |
| C05–C06 | HexEngine d53a4bf | scripts/check_gguf.c and test_edge_cli.py | 3.61 for final CLI run | [Build record](results/build.md) and [local fixtures](PROGRESS.md) | Repeat with original reference IDs if released |
| D01–D03 | HexEngine d53a4bf | scripts/token_check.py | – | [18 fixtures](results/token-fixtures.json) | Keep BOS handling explicit |
| D04–D06, E01–E05 | HexEngine d53a4bf | scripts/numerics.py | – | [Synthetic numerics](results/numerics.json) | Use as controls for real traces |
| E06 | HexEngine 99201da | scripts/compare.py and scripts/history.py | 0.40 per history analysis | [Next-token loss](results/teacher-forcing.md) and [margins](results/llama64.json) | Isolate Qwen row zero |
| F01–F02, L01–L02 | GGUF Precision cb9c05c | python -m gguf_lab.hexengine and unittest discover | – | [Three real layouts](results/layout.json) and [boundary tests](https://github.com/JLuethe/gguf-precision-lab/tree/cb9c05c/tests) | Preserve split and padding checks |
| F03–F06 | HexEngine 292349a | scripts/model.py and scripts/share.py | – | [Bounds](results/bounds.json) and [measured splits](results/shares.md) | Retain 0.20 share for Llama |
| G01–G03, G06 | Cascade dd8afa4 | research/v2/audit.py and tests/v2.py | – | [Inventory and interruption tests](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/tree/dd8afa4/research/v2) | Keep V1 immutable |
| G04, H01 | Cascade 3c0c635 | slice_check.py and splits.py | – | [BF16 slices and split audit](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/tree/3c0c635/research/v2) | Extend calibration diversity |
| G05 | Cascade fb8642f | lab.py build and audit.py | 606.79 and 16.21 | [355 identical payloads](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/tree/fb8642f/research/v2/evidence) | Recheck any new candidate |
| H02–H04 | Cascade 947128b | probe.cpp and routing.py | 28.02 and 0.60 | [502 uncovered pairs](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/947128b/research/v2/coverage.json) | Expand histories before calibration |
| H05 | Cascade d7498d0 | windows.py and paired_loss.py | 113.37 for scoring | [Loss interval includes zero](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/d7498d0/research/v2/evidence/report.json) | Increase independent document count |
| H06 | Cascade 12a6341 | paired_kld.py, tail.cpp and segments.py | 3171.22 for four full runs | [Candidate decision](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/12a6341/research/v2/DECISION.md) | Keep V1 as general control |
| I01, I03–I04, I06 | Qwen4 1c3516b | handoff_analysis.py and overlap_trace.py | – | [Request mix and overlap](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/1c3516b/accelerators/HANDOFF-ANALYSIS.md) | Check small HVX tails first |
| I02 historical, I05 | Qwen4 52b5f08 | draft_positions.py | 0.20 | [Draft position rates and combined startup](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/52b5f08/accelerators/draft-positions.json) | Historical lookup-only timer missing |
| I02 replacement | Qwen4 5197473 | startup.cpp | 41.84 and 5.81 | [Two CPU starts](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/5197473/accelerators/startup.csv) | Use separate timers in future server runs |
| J01–J06 | Inkling 17aec8a | capture.cpp, selection.py and traffic.py | 41.44 for four traces | [Cache and shortlist results](https://github.com/JLuethe/a16-inkling-2-mini-base/tree/17aec8a/benchmarks/ceiling) | Keep full projection for exact results |
| K01–K03, K05 | Cohere b3fa585 | fixtures.py, resample.py and transcripts.py | 1.81 for resampling | [Audio frontend and agreement](https://github.com/JLuethe/cohere-transcribe-2.0-Nano/tree/b3fa585/comparison) | Obtain human transcripts for WER |
| K04, K06 | Cohere 9c200f3 | boundaries.py | 2.81 and 2.61 for short sessions | [Boundary errors and repeated clips](https://github.com/JLuethe/cohere-transcribe-2.0-Nano/tree/9c200f3/comparison) | Test overlapping speech windows |
| L03–L05 | OpenCL 348125d | combined.py with results/timing.csv | – | [Five-backend ledger](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/348125d/results/x2/combined.md) | Keep mismatched depths and protocols separate |
| L06 | HexEngine lab | Review guard logs and run receipts | – | [Morning handoff](MORNING.md) | Follow the supervised recommendations |

[Paired streaming](results/paired.md) and [layer-level precision](results/precision.md) extend the fixed-history work with independent greedy runs, 128-row windows, CPU replay and two ablations. [Upstream draft](patches/precision-review.md).

[Complete calibration split](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/5dbfa7a/research/v2/ROUTING.md) extends H02–H04 with four rejection and set-overlap tests and 32 paired windows. Use research/v2/routes.sh with the original V1 and verified V2b models.

[Qwen4 e535130](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/e535130/accelerators/ASYNC-TAIL.md) adds 40 synthetic projection processes across two sweeps, three captured-input controls and CPU substitutions. The first routing callback assumed 16 rows at the last layer and stopped. Correcting it to the single requested output position recovered 625 sets. Peak across the real-input checks was 49.2°C.

[Historical startup audit at fc5bc5c](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/fc5bc5c/accelerators/HANDOFF-ANALYSIS.md#historical-startup-timing-audit) extends I02. The guarded startup-trace.py scan took 2.81 seconds and matched all nine client timings. Shard-only timings remain unavailable. The separate [thermal replay](results/qwen.md#supervised-recovery-plan) adds three guard tests covering threshold enforcement, cleanup on lost telemetry and the previously recorded cutoff. The nine-test guard run took 1.01 seconds.

The offline Qwen3 budget check ran scripts/address_budget.py and scripts/test_address_budget.py under guard in 0.21 seconds each. All 12 cases matched the 9ce915e packing code. Preserve the 128-slot supervised starting point. At the default CPU share 8192 slots exceed the address budget.
