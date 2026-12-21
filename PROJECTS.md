# Snapdragon X2 engineering projects

Use this file as the shared index. Keep implementation, raw results and detailed plans in each owning project. An open checkbox represents proposed work. Targets are research goals. Close an item only with reproducible evidence and record the tested scope.

## Priority order

1. Remove duplicate Qwen4 CPU computation in the live projection (#1).
2. Evaluate adaptive Cascade quantization (#18–19).
3. Develop SME matrix multiplication (#61–64).
4. Predict and cache expert accesses (#71–77).
5. Tune HexEngine CPU and NPU balance (#25–26).
6. Pursue OpenCL prefill parity with the CPU (#41–50).
7. Address FastRPC shutdown races (#86–87).
8. Build the unified benchmark platform (#91–100).
9. Expand precision validation (#31–40).
10. Eliminate remaining compatibility patches (#81–85 and #88–90).

## A. Qwen4 asynchronous inference

[Qwen4 repository](https://github.com/JLuethe/S16-Qwen4-35B-A3B) · Very high priority. Target 20% faster prefill with equivalent numerical accuracy.

- [x] 1. [Eliminate duplicate CPU rows](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/4e2b858b6ba5b17eea2c949d9f62f56dd7b62ae9/accelerators/SPLIT.md) in block zero for 16-token prefill. All 29 generated IDs matched in four cases. End-to-end gains remain unproven.
- [ ] 2. Generalize CPU/NPU matrix partitioning to additional shapes and split points.
- [ ] 3. Replace socket copies with shared memory.
- [ ] 4. Implement persistent NPU execution queues.
- [ ] 5. Reuse NPU input and output buffers across requests.
- [ ] 6. Benchmark CPU/NPU workload ratios.
- [ ] 7. Select partition sizes by prompt length.
- [ ] 8. Extend asynchronous execution across transformer layers.
- [ ] 9. Test overlapping attention and expert computation.
- [ ] 10. Compare full inference with optimized CPU execution across representative lengths.

## B. Nemotron Cascade 3 V2

[Cascade repository](https://github.com/JLuethe/nemotron-cascade-3-snapdragon) · Very high priority. Target higher quality than V2b at V1 generation speed.

- [ ] 11. Persist the volatile V2a model when the SSD reserve permits.
- [ ] 12. Complete the interrupted WikiText evaluation under supervision.
- [ ] 13. Expand calibration from 5,888 to 16,384 tokens.
- [ ] 14. Exercise the five missing layer and expert combinations.
- [ ] 15. Compare calibration using BF16 activations.
- [ ] 16. Build V2c with higher precision on expert down projections.
- [ ] 17. Build V2d with higher precision on expert up projections.
- [ ] 18. Choose quantization by layer sensitivity.
- [ ] 19. Choose quantization by expert sensitivity.
- [ ] 20. Compare quality, speed, memory and power across candidates.

## C. HexEngine performance

HexEngine Lab · Very high priority. Reproduce Kobo's published measurements with matching settings before claiming a speedup.

- [ ] 21. Measure HMX matrix utilization.
- [ ] 22. Profile HVX vector efficiency.
- [ ] 23. Measure VTCM allocation and utilization.
- [ ] 24. Test double buffering for weight transfers.
- [ ] 25. Sweep CPU co-streaming fractions.
- [ ] 26. Adjust the CPU workload dynamically.
- [ ] 27. Compare prefill batch sizes.
- [ ] 28. Investigate asynchronous KV transfers.
- [ ] 29. Optimize the SME language model head.
- [ ] 30. Measure sustained generation throughput.

## D. Hexagon accuracy

HexEngine Lab · High priority. Target CPU fidelity with less than 5% overhead.

- [ ] 31. Isolate the remaining Qwen2.5 block 26 divergence.
- [ ] 32. Trace quantization rounding by neuron.
- [ ] 33. Compare FP16, BF16 and FP32 accumulation.
- [ ] 34. Increase precision selectively during accumulation.
- [ ] 35. Choose precision dynamically for sensitive layers.
- [ ] 36. Expand independent generation to 100 prompts.
- [ ] 37. Compare 256-token continuations.
- [ ] 38. Diagnose first-token divergence on poetry.
- [ ] 39. Measure drift with increasing context.
- [ ] 40. Maintain a model-specific precision compatibility table.

## E. Adreno X2-90 OpenCL

[OpenCL Lab](https://github.com/JLuethe/snapdragon-x2-opencl-lab) · Very high priority. Track 700, 1,000, approximately 1,384 and 1,500+ prompt tokens/s against matched CPU controls.

- [ ] 41. Profile individual kernel execution times.
- [ ] 42. Measure effective per-kernel bandwidth.
- [ ] 43. Identify independent CPU work during the nine event waits.
- [ ] 44. Stage inputs asynchronously.
- [ ] 45. Reuse scratch allocations across requests.
- [ ] 46. Optimize Q4 integer matrix multiplication.
- [ ] 47. Investigate Adreno integer dot products.
- [ ] 48. Improve GPU weight layouts.
- [ ] 49. Fuse normalization and quantization where correct.
- [ ] 50. Compare upstream and patched OpenCL builds at matched revisions.

## F. GPU attention and synchronization

OpenCL Lab · High priority. Preserve the existing safety fences until supervised validation.

- [ ] 51. Model flash-attention memory traffic offline.
- [ ] 52. Investigate sharing KV data across attention heads.
- [ ] 53. Develop alternative attention tiles.
- [ ] 54. Simulate query and key block sizes.
- [ ] 55. Evaluate GPU-resident rotary embeddings.
- [ ] 56. Match CPU normalization arithmetic on GPU.
- [ ] 57. Isolate flash-attention rounding differences.
- [ ] 58. Design an event-driven alternative to the 2,640 archived queue finishes.
- [ ] 59. Increase bounded attention tests incrementally after correctness checks.
- [ ] 60. Validate long contexts under supervision.

## G. Oryon CPU and ARM SME

CPU kernel experiments in the respective model repositories · High priority. Target 10–20% higher sustained performance across representative models.

- [ ] 61. Compare SME and NEON matrix multiplication.
- [ ] 62. Develop an SME IQ4_NL kernel.
- [ ] 63. Tune Q4_0 for Oryon.
- [ ] 64. Profile SME2 instruction utilization.
- [ ] 65. Sweep 4, 6, 8, 12, 16 and 18 threads.
- [ ] 66. Compare performance and efficiency core scheduling.
- [ ] 67. Tune cache blocking.
- [ ] 68. Sweep software prefetch distances.
- [ ] 69. Select thread counts separately for prefill and decode.
- [ ] 70. Diagnose remaining SVE regressions.

## H. Inkling and MoE acceleration

Inkling, Qwen4 and Cascade · High priority. Reduce memory traffic per token without altering predictions.

- [ ] 71. Measure expert frequencies across workloads.
- [ ] 72. Identify consistently active experts.
- [ ] 73. Cache frequently used experts.
- [ ] 74. Predict upcoming expert loads.
- [ ] 75. Measure reuse between consecutive tokens.
- [ ] 76. Quantify memory savings from selective residency.
- [ ] 77. Evaluate routing-aware weight prefetch.
- [ ] 78. Develop CPU/NPU expert scheduling.
- [ ] 79. Compare shared and routed expert offload.
- [ ] 80. Test caching across Qwen4 and Cascade.

## I. Upstream and native Linux compatibility

HexEngine and OpenCL labs · High priority. Track the path to using stock upstream software.

- [ ] 81. Monitor [llama.cpp #35252](https://github.com/ggml-org/llama.cpp/pull/35252).
- [ ] 82. Monitor [HexEngine #2](https://github.com/abdelkareemkobo/hexengine/pull/2).
- [ ] 83. Rebase the argsort pointer correction.
- [ ] 84. Revalidate the MoE division-by-zero correction.
- [ ] 85. Revalidate OpenCL workgroup sizing.
- [ ] 86. Prepare a FastRPC shutdown issue with timestamp evidence.
- [ ] 87. Test a local FastRPC shutdown correction.
- [ ] 88. Prepare a Mesa Rusticl subgroup compatibility report.
- [ ] 89. Automate testing against new llama.cpp commits.
- [ ] 90. Track required local patches in a compatibility dashboard.

## J. Unified benchmarks

Cross-project research · High priority. Retain model-specific measurements in their source projects.

- [ ] 91. Build a CPU, Vulkan, OpenCL, Hexagon and HexEngine leaderboard.
- [ ] 92. Standardize hashes and benchmark settings.
- [ ] 93. Record time to first token.
- [ ] 94. Measure tokens per joule.
- [ ] 95. Record sustained thermal performance.
- [ ] 96. Include GGUF Precision Lab accuracy results.
- [ ] 97. Evaluate Cohere Transcribe with Kobo's archived implementation.
- [ ] 98. Detect performance regressions automatically.
- [ ] 99. Generate shareable benchmark graphics.
- [ ] 100. Publish a native Linux Snapdragon X2 inference report.

## Stretch projects

These are candidates for independent repositories after initial feasibility checks.

- [ ] Heterogeneous inference scheduler
- [ ] Oryon-specific llama.cpp CPU kernels
- [ ] Adaptive MoE quantization engine
- [ ] Expert prediction and caching
- [ ] Native Linux Hexagon runtime diagnostics
- [ ] Power-aware inference scheduler
- [ ] ARM SME microbenchmarks
- [ ] Automated model optimizer
- [ ] Native Linux speech recognition acceleration
- [ ] Local workload distribution across CPU, GPU and NPU

## Operating limits

Use scripts/guard.py for workloads. Require AC, healthy sensors, at least 20 GiB of free SSD capacity including temporary files and a start temperature below 58 °C. Sample every 0.2 seconds. Use a 75 °C early stop and never exceed the 80 °C workload cutoff. Run one intensive benchmark at a time. Never automatically retry a thermal or hardware failure. Reserve previously unstable GPU tests for supervision. Preserve models, configurations and builds. Do not reboot or change firmware or the running kernel.
