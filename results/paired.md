# First token and streaming generation

Each measurement starts a new process, waits for readiness and submits the same 512-token train-record prompt twice. The first request warms the process. After the first token, we time 64 more tokens at the parent pipe. First-token latency includes request handling, prompt processing and the first output. Decode includes streaming overhead. Startup includes model loading with uncontrolled page cache residency. No prompt prefix is reused across requests.

Medians across three launch orders follow. Parent wall clock in milliseconds and tokens/s. The [Llama](paired-llama.json) and [Qwen2.5](paired-q25.json) records retain every observation, hashes, process peak RSS, start and peak temperatures. RSS excludes unmapped accelerator memory. Peak across these 30 processes was 58.7°C.

| Model | Backend | Ready ms | Warm first ms | Decode | Decode range |
|---|---|---:|---:|---:|---:|
| Llama 1B | CPU F16 KV | 397.5 | 698.5 | 34.2 | 22.5–90.3 |
| | CPU Q8 KV | 389.1 | 853.3 | 96.0 | 7.9–98.7 |
| | HTP0 | 451.0 | 156.8 | 44.1 | 42.3–46.6 |
| | HexEngine sketch | 268.2 | 99.6 | 210.1 | 199.1–211.4 |
| | HexEngine full INT8 | 126.9 | 101.0 | 164.5 | 163.7–164.9 |
| Qwen2.5 1.5B | CPU F16 KV | 775.3 | 1178.4 | 46.3 | 12.6–69.7 |
| | CPU Q8 KV | 769.8 | 1344.8 | 74.0 | 73.2–75.6 |
| | HTP0 | 622.2 | 194.8 | 32.1 | 31.0–32.3 |
| | HexEngine sketch | 310.2 | 155.4 | 158.2 | 158.0–158.6 |
| | HexEngine full INT8 | 167.3 | 156.7 | 132.1 | 128.2–132.6 |

All 65 greedy tokens matched the CPU across both requests and all configurations within each model. This structured prompt produced only 38 distinct Llama tokens and 25 distinct Qwen tokens. It gives weak coverage of free-form generation. The sketch head trades about 140 ms of additional startup for faster streaming. Native short-history generation in the [morning report](../MORNING.md) uses a different starting context and timer.

## Placement and reproduction

Use the lab model files and fixtures at local/64.ids, local/512.ids and their local/q25 equivalents. Set LAB_LIB to the Snapdragon b12973 library directory with headers in the adjacent include directory, RPC to the working FastRPC directory and ADSP_LIBRARY_PATH to the validated DSP paths. Run from the lab root on AC. Each stage rejects existing logs. Inspect the short tests before progressing.

```sh
bash scripts/run-paired.sh llama build
bash scripts/run-paired.sh llama test
bash scripts/run-paired.sh q25 test
# For each validated model, run a, b and c separately
bash scripts/run-paired.sh llama a
bash scripts/run-paired.sh llama b
bash scripts/run-paired.sh llama c
python3 scripts/paired-report.py llama
```

All contexts use 4096 slots. The b12973 CPU and HTP0 tests use 12 threads on cores 0–11 and process utilization clamps 0–480. HTP0 logged 17/17 and 29/29 layers offloaded with FP16 matrix mode, CPU attention selection and F16 KV. HexEngine uses native scheduling, Q8 KV and a 20% feed-forward CPU share. These are deployment comparisons under different scheduling constraints. Large CPU stalls make the CPU rows unsuitable as a peak-throughput baseline.

## Affinity check

On Llama CPU F16 KV, [six further runs](affinity.json) alternated the same 12 workers on cores 0–11 and 6–17. Median warm first token fell from 698.9 to 564.6 ms on the higher-clocked cores. Decode fell from 35.8 to 6.9 tokens/s and remained erratic. Every request retained the same 65 tokens. Peak was 56.2°C. Avoid recommending this placement for generation. Run scripts/affinity.sh and scripts/affinity-report.py after the paired baseline to reproduce.
