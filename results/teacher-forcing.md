# Fixed-history CPU and HexEngine loss

The [Llama control](llama-history.json) and [Qwen2.5 control](q25-history.json) score the actual next input ID on the existing short histories. The final position contributes to distribution comparisons only. Both sides use the same history within a row. Each row has its own tokenizer, text and BOS policy.

| Model | Next tokens | CPU perplexity | HexEngine full INT8 head | Mean KL in nats over all 64 | First row share of total KL |
|---|---:|---:|---:|---:|---:|
| Llama 3.2 1B | 63 | 210.634 | 210.446 | 0.001449 | 1.42% |
| Qwen2.5 1.5B | 63 | 6.156 | 5.922 | 0.026875 | 81.20% |

For Qwen2.5 the mean CPU-to-HexEngine KL in consecutive groups of 16 was 0.097524, 0.005482, 0.003864 and 0.000632. The first position accounts for most of the difference. Excluding that row from the diagnostic reduces the mean to 0.005132. Its context is still present in every later position. This cannot identify which layer created the outlier.

On Llama the four means were 0.001363, 0.001619, 0.001466 and 0.001347. There is no steady growth over these 64 positions. Neither short prompt supports a quality ranking. Run scripts/history.py on a directory containing 64.ids, cpu.bin and hex.bin from one matched trace. Compare only identical token histories.
