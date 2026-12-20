# Draft for HexEngine maintainers

**Qwen2.5 1.5B first-position divergence between HMX prefill and GEMV**

On Linux AArch64 with v81 at 9ce915e, the first 64 IDs from the [train fixture](../scripts/fixtures.py) reproduce an outlier at row 0. Use Qwen2.5 1.5B Instruct Q4_K_M with 4096 context, Q8 KV and the default 20% CPU share. Set HEX2_PROMPT_IDS to the ID file and HEX2_PF_CHECK to 64. We expected both paths to produce similar hidden vectors. Worst cosine was 0.8715886 at position zero, with 62/64 INT8 winners shared between paths.

[Layer measurements](../results/precision.md) show a large cancellation in block 26. The first position is especially sensitive to quantization of the normalized input to gate and up. Rounding only that row improved three CPU KL comparisons and preserved 302 of 320 CPU winners. Processing the first row as GEMV preserved 303. Neither experiment restores parity.

Would an opt-in diagnostic reporting the first differing winner and a separate row-zero cosine be useful? Keep the model-specific rounding experiment local until more models and contexts are checked.

Draft only. Repository issue search returned no matches on 20 December 2026. No post or PR was sent. AI assistance was used for investigation, patches and text.

## Tested diagnostic candidate

[The isolated host patch](prefill-detail.patch) adds an optional line to HEX2_PF_CHECK. Set `HEX2_PF_DETAIL=1` to print the cosine at position zero, the position of the lowest cosine, and the first pair of differing INT8-head token IDs. The existing worst relative error position measures a different quantity. This patch changes reporting only. No model-specific rounding changes are included.

The patch passed git apply --check on current HexEngine HEAD 9ce915e13ab374f32b5641eaa917db656f88ef1c. The Linux test host also used the separate FastRPC cleanup patch. The DSP library stayed unchanged. All cases ran with the original 20% CPU share, 4096 slots and INT8 head.

| Case | Agreement | Worst relative error row | Lowest cosine row | First difference, HMX / GEMV | Peak °C |
|---|---:|---:|---:|---|---:|
| Llama smoke | 2/2 | 1 | 1 | None | 65.1 |
| Llama control | 64/64 | 31 | 16 | None | 50.8 |
| Qwen2.5 control | 62/64 | 0 | 0 | Row 0, 279 / 264 | 56.6 |
| Qwen2.5 detail unset | 62/64 | 0 | Unreported | Unreported | 55.0 |
| Llama prose | 123/128 | 20 | 69 | Row 38, 297 / 2362 | 56.2 |

For reproduction copy the pinned host, include directory and generated dsp/out into local/pf-detail. Apply the cleanup and diagnostic patches there with strip level one. Build host/build.sh under the guard with the existing SDK environment. Use the original [window fixtures](../results/precision.md). Run [check-detail.sh](../scripts/check-detail.sh) with smoke first, then llama, q25, off and later. Run [verify-detail.py](../scripts/verify-detail.py) with NumPy under the guard. All four longer cases reproduced their original summary lines exactly. Independent argmax over each saved full-vocabulary capture confirmed the counts and the enabled first differences. The disabled control printed no additional line.

The GitHub issue and pull request inventory showed only the original release PR on 20 December. No upstream submission was made.
