# December 20 X2 follow-up

- [x] [Qwen2.5](results/diverse.md) — compare 1,024 positions and evaluate two prefix workarounds. Accuracy remains imperfect.
- [x] [Qwen4](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/9c02ae44233741087d02873689e94118968d7009/accelerators/COMPACT.md) — measure an asynchronous projection with a captured input. The four-row median fell from 489 to 468 µs. End-to-end speed is unknown.
- [x] [Cascade](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/c2ab1f0b4412a8ad8e0eadbc25b1aa40949277bc/research/v2/DIVERSE.md) — compare 973 matched tokens per model. Unseen V2b layer and expert combinations fell from 274 to 11.
- [x] [OpenCL](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/36f67161e991b9b215ebd93f6c8fbc37b261e83b/results/overnight/sync64.md) — profile short waits and explain all 2,640 archived 8K finishes offline.
- [x] [HexEngine PR draft](patches/prefill-detail-pr.md) — the [isolated patch](patches/prefill-detail.patch) applies to upstream 9ce915e and builds. Run scripts/submission-check.sh inside the lab guard to rebuild and test default and opt-in output. No upstream submission.
- [x] [FastRPC](results/shutdown.md) — classify two errors in 31 shutdown sequences. A race remains a hypothesis pending timestamped instrumentation.

The largest recorded inference peak was 63.2 °C. About 23.4 GiB remained free. No long-context GPU work, kernel changes or thermal retries. llama.cpp #35252 and #35275 were still open at the final check. Next priorities are testing changing inputs on the Qwen4 path, measuring held-out Cascade quality and isolating listener timing in a local FastRPC build.
