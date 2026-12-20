# Draft for HexEngine maintainers

**Qwen2.5 1.5B first-position divergence between HMX prefill and GEMV**

On Linux AArch64 with v81 at 9ce915e, the first 64 IDs from the [train fixture](../scripts/fixtures.py) reproduce an outlier at row 0. Use Qwen2.5 1.5B Instruct Q4_K_M with 4096 context, Q8 KV and the default 20% CPU share. Set HEX2_PROMPT_IDS to the ID file and HEX2_PF_CHECK to 64. We expected both paths to produce similar hidden vectors. Worst cosine was 0.8715886 at position zero, with 62/64 INT8 winners shared between paths.

[Layer measurements](../results/precision.md) show a large cancellation in block 26. The first position is especially sensitive to quantization of the normalized input to gate and up. Rounding only that row improved three CPU KL comparisons and preserved 302 of 320 CPU winners. Processing the first row as GEMV preserved 303. Neither experiment restores parity.

Would an opt-in diagnostic reporting the first differing winner and a separate row-zero cosine be useful? Keep the model-specific rounding experiment local until more models and contexts are checked.

Draft only. Repository issue search returned no matches on 20 December 2026. No post or PR was sent. AI assistance was used for investigation, patches and text.
