# Ranked X2 investigations

Keep the [project index](PROJECTS.md) as the task catalog. This run follows the revised priority order. Protect the thermal stop on the interrupted WikiText evaluation and keep the V2a model in its original private location.

- [x] 1. [Qwen4 split](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/4e2b858/accelerators/SPLIT.md) validated on block zero.
- [x] 2. Adaptive Cascade allocation and held-out sample comparison.
- [x] 3. SME matrix multiplication including scales and unpacking.
- [x] 4. Predictive expert cache replay with explicit transfer accounting.
- [x] 5. HexEngine CPU fraction sweep with output checks.
- [ ] 6. OpenCL prefill parity with matched CPU.
- [ ] 7. FastRPC listener teardown correction.
- [x] 8. Unified five-backend measurement platform.
- [x] 9. Additional independent greedy continuation checks.
- [ ] 10. Stock upstream build and local patch retirement.

Checked items cover the stated experiments. See the [project index](PROJECTS.md) for wider integration work.

## Engineering decisions

1. The Qwen4 block-zero split removed four of sixteen CPU rows. The host interval through join was 4.895 ms versus 6.106 ms for CPU. All 29 generated IDs matched. Overall latency improved in two of four pairs. Hold wider deployment pending a safe worker lifetime and more evidence.
2. [Cascade precision and caching](https://github.com/JLuethe/nemotron-cascade-3-snapdragon/blob/269c62e/research/v2/ADAPTIVE.md) reduced weighted error on held-out rows by 50.37% at a projected cost of 438 MiB. Five whole tensors are an immediately expressible alternative, saving 29.86% error. Full-model quality remains unknown. Keep V2a intact and defer a second GGUF until storage permits.
3. [Scaled SME and GPU tests](https://github.com/JLuethe/snapdragon-x2-opencl-lab/blob/f6c7187/UPSTREAM.md) include block scales and Q4 unpack. At core 6 the SME tile took 2.01 µs versus 3.59 µs for simple NEON.
4. Discounted expert usage saved 933 logical V2b loads versus 33,427 LRU loads at 16 slots. Prefetch cost more. Collect independent traces before adding a runtime policy.
5. The fastest observed CPU split has only a 1.2% lead over the default. Keep the default.
6. OpenCL local stride padding had inconsistent effects. The previous matched 1B pp2048 medians remain 740 GPU versus 1,409 CPU tokens/s. No new long-context GPU run.
7. [Listener candidate](patches/listener-stop.patch) passed the single-session journal tests below. Multi-handle teardown and genuine remote failure propagation remain open.
8. Download the [offline dashboard](results/league.html) or [CSV](results/league.csv). The 52 records form 11 groups across CPU, Vulkan, OpenCL, Hexagon and HexEngine. Each group has one model, protocol and metric. The dashboard distinguishes an unscored warm benchmark from paired continuations. Rebuild with `python3 scripts/leaderboard.py` with the OpenCL lab beside this checkout. Run `python3 -m unittest discover -s scripts -p test_league.py` to check the output and reject incompatible data.
9. The new prompts expose substantial token divergence. Keep both suites in the accuracy gate.
10. Stock 6a72ead8 still rejects the device. Seven local fixes pass registration and isolated compilation but fail full kernel initialization on missing subgroup definitions. No patch can be retired on that evidence.

## Qwen2.5 1.5B Q4_K_M

[Per-session results](results/ranked.json) include hashes of generated IDs, timings and journal classification. The [original suite](results/free.md) uses ten 128-token histories, with greedy generation up to 64 IDs and Q8 KV. CPU controls came from that run. Each new HexEngine process used an INT8 head and the isolated FastRPC candidate.

| Requested CPU fraction | Actual FFN rows of 8,960 | Median reported tok/s | Median prefill ms | Exact CPU matches |
|---:|---:|---:|---:|---:|
| 0.15625 | 1,280 | 140.36 | 38.96 | 7/10 |
| 0.20 | 1,792 | 139.72 | 38.59 | 7/10 |
| 0.21875 | 2,048 | 141.44 | 38.75 | 7/10 |

One pass per case and setting gives little resolution for small differences. All ten default outputs reproduced the earlier HMX sequences.

The [new suite](scripts/novel.py) uses a shared coastal setting truncated to fit ten distinct task endings. Fresh CPU and device processes generated their own continuations. All used 128 input tokens and the default split where applicable.

| Prefill | Complete matches | Sum of shared prefix lengths | Median prefill ms |
|---|---:|---:|---:|
| HMX | 0/10 | 165 | 38.64 |
| One initial GEMV | 0/10 | 195 | 43.74 |
| Two initial GEMVs | 0/10 | 175 | 48.56 |

One GEMV delayed divergence in aggregate at a cost of 5.1 ms. Exact agreement is sensitive to greedy branching. This test cannot determine answer quality or isolate a cause. Next compare logits at the first mismatch under identical histories.

## FastRPC

The candidate sets shutdown intent under the domain mutex before remote exit and clears it during initialization. A listener waking with bad state can exit quietly during that interval. A listener unable to acquire a reference during intentional deinitialization can stop without releasing an unowned reference. Other callers keep the normal acquisition behavior. This changes error handling and does not prove the timing overlap is gone.

All 60 candidate journals showed ordered teardown with no classified error. The [historical run](results/free.json) recorded 22 listener bad states and four failed acquisitions in 30 sessions. The cohorts differ. No system library, daemon or firmware was changed.

With the original local controls, configured FastRPC cee3789f, both GEMV builds, LAB_LIB, RPC and DSP paths available, run scripts/build-listener.sh and scripts/novel.py individually under scripts/guard.py. From the lab root use these commands once in a fresh results workspace. The session runner guards each separate process and refuses existing attempts.

```bash
bash scripts/rank-session.sh {math,json,arabic,chinese,sql,dialogue,markdown,poem,prose,code}/{0.15625,0.2,0.21875}
bash scripts/rank-session.sh {harbor,puzzle,editor,lesson,budget,letter,types,weather,unit,museum}/{cpu,0.2}
bash scripts/rank-session.sh {harbor,puzzle,editor,lesson,budget,letter,types,weather,unit,museum}/{first,two}
python3 scripts/rank-report.py
```

Peak sampled temperature for the 70 new Qwen2.5 processes was 62.8 °C. The filesystem had 23.3 GiB free at reporting time. The previous thermal stop on WikiText remains in force.
