# Llama 1B CPU share and output head

On Balanced with 4096 context slots and the 64-ID documentation fixture, each trial started a fresh host and generated 64 tokens. The middle round reversed order. All readings below are medians of three trials from [the individual samples](share.json). The highest sampled temperature was 56.6°C. The separate head verification run reported 0/65 mismatches against the full INT8 head and is excluded from timings.

| Requested CPU fraction | CPU neurons per layer | Head | Tokens/s | Head ms | DSP wait ms | CPU wait ms | Response matching default |
|---|---:|---|---:|---:|---:|---:|---:|
| 0 | 0 | Sketch | 167.0 | 2.16 | – | – | 3/3 |
| 0.125 | 1024 | Sketch | 257.8 | 0.57 | 0.013 | 1.571 | 0/3 |
| 0.20 | 1536 | Sketch | 262.5 | 0.54 | 0.331 | 0.803 | 3/3 |
| 0.25 | 2048 | Sketch | 252.3 | 0.56 | 0.604 | 0.801 | 3/3 |
| 0.20 | 1536 | Full INT8 | 193.0 | 1.88 | 0.328 | 0.811 | 3/3 |

Retain the existing 0.20 default. The lower 0.125 share reduced DSP wait, increased CPU wait and consistently changed the generated text. The zero-share run also had a much slower host head. The total difference therefore cannot be attributed to DSP work alone. At 0.20, the sketch path was 36% faster than full INT8 on this short fixture. Matching text here does not prove equivalent logits.

Run scripts/share.py with the validated Llama GGUF and a fresh result directory after the cleanup smoke check. Use scripts/share_report.py on that directory. The hashes cover rendered response text between delimiters. The FastRPC listener shutdown diagnostic still appears. The battery reported Full and zero power, and the connected USB supply reported zero voltage. These counters cannot establish wall energy.
