# Snapdragon X2 · December 21 working report

## Interruption and recovery

At 21:53 Pacific on December 20 the Linux memory-pressure manager terminated the terminal group while loading Inkling. The incomplete capture has no final temperature or exit code. The session could not check PRs or run benchmarks while disconnected. Work resumed at 07:23 Pacific on December 21. Both [llama.cpp #35252](https://github.com/ggml-org/llama.cpp/pull/35252) and [HexEngine #2](https://github.com/abdelkareemkobo/hexengine/pull/2) were open at the first checks at 05:49 and 15:23 UTC. The former had one approval. Argsort remains conditional on merge.

The [isolated runner](ISOLATION.md) passed 25 Python tests and a separate systemd scope check. New traces used a fresh comparison conversation and service memory ceilings. No automatic retry of the interrupted case. A later command-line fixture mistakenly started a real loopback server during an Inkling run. It was terminated during loading after 15 seconds. The port closed and that timing series was discarded. An isolated fixture with a dummy executable verified both the V2a override and baseline default without invoking a model.

## Results and reproducibility

- [Model selection](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/1ad6b9a/CASCADE-SELECTION.md) identified the V2a expert type in five scripts. Checks used an explicit path. The removed Q4_K_M and BF16 copies remain absent.
- A CPU-only V2a run on cores 0 and 1 reproduced the four archived negative log-likelihood sums over 383 predictions and all four displayed answers. The archive contains only the first displayed line of each response. Full historical token equality remains unverified. The peak was 53.2°C.
- [Route predictions](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/49b4eea/benchmarks/REUSE.md) used new traces across three models. Coverage and precision move in opposite directions. None of the predictions justify copying full expert weights.
- [Activation precision](results/activation-choice.md) separates gate, up and down input quantization across 102 CPU replays. Test higher precision on the shared gate and up input first. The recorded hidden states do not identify a first layer changing the vocabulary winner.

## Run manifest

The growth column gives the additional disk budget passed to the guard, including scratch. Each run requires the 20 GiB reserve in addition to its budget.

| Case | Required local artifacts | Mode | Growth GiB |
|---|---|---|---:|
| Cascade validation | V2a receipt and model, four fixed passages, b12973 eval | CPU | 2 |
| Routing capture | b12973 CPU capture, conversation 1, 4 or 7 and one retained model | CPU | 1 |
| Distance sweep | Inkling Q4_K_M, weighted CPU module, pinned checker | CPU | 1 |
| Activation replay | Qwen2.5 source GGUF, compiled helper and six input traces | CPU | 2 |
| KV estimates | Recorded per-plane metrics | Offline | 1 |
| Qwen4 event probe | Q4_K_XL, private split module, matching HTP host and RPC | Device after fixtures | 1 |
| Mixed precision rebuild | Deleted BF16 or downloaded source weights | Excluded | — |
| Unstable attention | Supervision required | Excluded | — |
