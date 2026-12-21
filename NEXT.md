# Follow-up validation
- [x] [Cascade V2a](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/main/research/v2/CALIBRATED.md) rebuilt and measured on 10,200 Python predictions and 4,590 WikiText predictions.
- [ ] Remaining 22 WikiText chunks blocked by a 75.2 °C thermal stop. No automatic retry.
- [x] [Qwen4 live projection](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/master/accelerators/LIVE.md) matched 29 generated IDs in four paired runs.
- [x] [FastRPC timing](results/rpc-timing.md) confirmed both shutdown orderings.
- [x] [Qwen2.5 independent continuations](results/free.md) matched seven of ten CPU sequences in each mode.
- [x] Submitted [HexEngine #2](https://github.com/abdelkareemkobo/hexengine/pull/2).
