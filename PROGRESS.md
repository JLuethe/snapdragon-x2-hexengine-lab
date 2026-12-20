# X2 overnight handoff · 20 December 2026

The [extended checklist](OVERNIGHT-BACKLOG.md) tracks individual checks. A checked item requires a saved result. Keep raw inputs and run logs local.

- [ ] Build two copies of HexEngine and compare host and DSP artifacts
- [ ] Reproduce Llama 1B, Qwen2.5 1.5B and Qwen3 8B results
- [ ] Compare Hexagon precision and CPU work shares
- [ ] Benchmark SME and Oryon controls
- [ ] Generate and evaluate Cascade V2b from verified source tensors
- [ ] Model Qwen4 handoff and asynchronous execution
- [ ] Build and evaluate Vulkan 35275 against its base
- [ ] Check merged OpenCL code and remaining portability patches
- [ ] Investigate OpenCL accuracy and performance
- [ ] Evaluate archived Cohere implementation
- [ ] Evaluate Inkling routing and vocabulary optimizations
- [ ] Validate GGUF precision and sizing estimates
- [ ] Build comparable leaderboard and regression checks
- [ ] Review upstream contributions
- [ ] Close extended checks and record remaining blockers

## Initial checks

The 18:20 UTC GitHub poll found 35252 and 35275 open. 34503, 35161, 35166 and 30821 were merged. A local watcher records changes every 30 minutes while active.

The pinned source is 9ce915e. The cached v0.8 container lacks Make and the host lacks Ninja. The local SDK with native CMake, Make and QEMU reached DSP compilation.

## First measurements

[The Llama control](results/llama1b.md) reached 5,155.5 pp512 and a median 260.7 tokens/s for 64 decode steps. The [CPU comparison](results/llama64.json) closes E06 for the first document. Next, test additional histories and both Qwen models. Peak recorded in the guarded CPU timing series was 78.4°C. The initial build predates peak logging.

PR 35252 has one approval and a request for a second review. No additional PR was submitted. The local FastRPC cleanup candidate needs more testing.
