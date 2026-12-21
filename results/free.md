# Qwen2.5 prefix optimization during independent generation

**Keep the current HMX default.** Moving two tokens to GEMV improved the earlier [fixed-history distribution comparison](diverse.md). Here the prefix variants cost more prefill time and matched the same seven complete CPU responses.

We supplied ten separate 128-token histories to Qwen2.5 1.5B Instruct Q4_K_M. Each backend generated greedily in a fresh process, feeding back its own predictions until EOS or 64 output tokens. The reference used CPU llama.cpp b12973 with Q8 KV. HexEngine used Q8 KV, the full INT8 head and a 20% CPU share. These tests measure agreement with that CPU implementation. They do not grade answer quality.

| Prefill | Exact sequences | Sum of shared prefix lengths | Median prefill |
|---|---:|---:|---:|
| HMX | 7/10 | 494 | 38.66 ms |
| One initial GEMV | 7/10 | 494 | 43.70 ms |
| Two initial GEMVs | 7/10 | 494 | 48.76 ms |

Arithmetic, JSON, Arabic, Chinese, SQL, dialogue and Markdown each matched all 64 generated IDs. On poetry the first generated token differed. Prose and Python both shared 23 tokens before divergence. On Python, the CPU generated 46 tokens, compared with 56, 53 and 46 respectively. The two-token variant matched the CPU length but differed in content. All three device continuations differed from each other for prose and Python. The repetitive synthetic examples and single fixed-order timing pass limit generalization.

## Reproduction

Use existing controls from scripts/windows.sh and both scripts/first-gemv.sh builds, the local/greedy CPU executable, and a configured FastRPC source tree. Export RPC, LAB_LIB and ADSP_LIBRARY_PATH as for the paired runs. Run scripts/trace-rpc.py inside guard.py to create an isolated instrumented library. From the lab root run

```bash
bash scripts/free-q25.sh math json arabic chinese sql dialogue markdown poem prose code
python3 scripts/free-report.py
```

The runner guards each inference separately. Preserve output directories after failures. The [report](free.json) includes SHA-256 hashes of compact JSON token arrays, lengths, timing and [shutdown events](rpc-timing.md). Raw outputs stay local. Across 30 instrumented shutdowns, 22 journals recorded bad state, four recorded code 107 and four recorded neither. All reached listener teardown completion. Peak sampled temperature was 65.9 °C.
