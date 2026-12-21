# host — Show the first INT8-head disagreement in the prefill check

The existing summary reports the largest relative error, the lowest cosine and a count of matching winners. They can describe different rows. For a 128-token Llama 3.2 1B example the largest relative error occurred at row 20, the lowest cosine at 69 and the first winner change at 38.

This change adds one opt-in line when HEX2_PF_CHECK runs with HEX2_PF_DETAIL=1. It reports the cosine of row zero, the row with lowest cosine, and the first differing HMX and GEMV token IDs or an explicit all-agree message. Indices start at zero. It reuses both existing head evaluations. The default summary, exit status, DSP code, weights and numerical path are unchanged.

## Reproduction

On a configured v0.2 host with matching model and image, set IDS to a whitespace-separated file of 64 prompt IDs. For the Qwen2.5 1.5B Instruct Q4_K_M example use [the train fixture](https://github.com/JLuethe/snapdragon-x2-hexengine-lab/blob/main/scripts/fixtures.py).

```sh
export HEX2_PROMPT_IDS="$IDS" HEX2_PF_CHECK=64 HEX2_LM_MODE=int8 HEX2_CPU_FRAC=0.20
unset HEX2_PF_DETAIL
host/hex2_main "$IMAGE" "$MODEL" 1 --ctx 4096
HEX2_PF_DETAIL=1 host/hex2_main "$IMAGE" "$MODEL" 1 --ctx 4096
```

On Snapdragon X2 Linux, both runs reported 62/64 agreeing winners. The second also printed

```text
  row 0 cosine 0.8715886 | worst cosine row 0 | first INT8-head disagreement at row 0 (HMX 279, GEMV 264)
```

## Validation

The host-only patch applied and built in isolation against 9ce915e13ab374f32b5641eaa917db656f88ef1c with generated DSP stubs. A mock-head test compiled the original and patched reporting loops and compared output with the flag unset, 0 and yes. With 1 it checked complete agreement and a first disagreement distinct from the lowest cosine.

Five hardware checks used a Linux host with a separate buffer cleanup patch. The four longer checks retained their previous summary lines. Independent argmax over paired vocabulary captures confirmed agreement counts and first differences. The diagnostic localizes discrepancies between two device paths. It does not identify a correct answer or repair numerical divergence.

[Hardware evidence](https://github.com/JLuethe/snapdragon-x2-hexengine-lab/blob/main/patches/precision-review.md) · [Host test](https://github.com/JLuethe/snapdragon-x2-hexengine-lab/blob/main/scripts/test-detail.py)

AI assistance was used to develop the patch, tests and description.
