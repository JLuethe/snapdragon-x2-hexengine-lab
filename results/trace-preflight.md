# Qwen2.5 supervised trace preparation

Hardware remains stopped after the listener error. These are build and offline checks. N092–094 still require real captures.

## Reference check

[Six archived first rows](norm26.csv) use the saved block 26 post-attention residual at PC 291, GGUF normalization gain and model epsilon. The [independent reference](../scripts/norm26.py) matched all 4,608 prefill normalization values at PC 292 after rounding the CPU result to FP16. Decode differed by at most 3.82e−6. Each path used its own residual. This bounds the normalization error on these rows without comparing unequal incoming residuals. It does not establish the effect of the selective activation quantizer.

## Isolated builds

Use the pinned 9ce915e checkout in local/second, the validated local/trace host, saved import list and the SDK variables from the lab build. Under the isolated runner use two small cores, 3 GiB memory ceiling, 1 GiB growth and 210 seconds per build. Invoke bash scripts/build-vtcm.sh NEW_DIRECTORY MODE once per fresh directory. Only the private build directory receives the generated library.

- ring uses PCs 0 and 1 on A/B/A. The probe repurposes eight padding words within the DSP mailbox cache line. It records the memory grant, ring offset, slot bytes and count, end of the highest issued weight transfer, number of chunks, slot mask and reuse count. The reservation includes space for every slot. Issued DMA extent excludes other VTCM users and does not establish physical traffic or live peak occupancy. The instrumentation adds overhead and should stay out of timing runs.
- selective applies the existing layer26 patch and captures PCs 291 and 292. Compare against the reference with round-half-away in groups of 256 followed by FP16 storage on prefill. Decode uses the unmodified reference. Check intermediate vectors directly before revisiting final logits.
- matched replaces only the first normalized row for debug dumps at PCs 0 and 1. Each 32-value block has maximum absolute code 127 with scale 1/128. Both Q8 grouping sizes and FP16 can represent the same input. B negates A. Compare projection outputs including bias against CPU. Other rows, batch shape, weight decoding and backend arithmetic may still differ.

Use scripts/vtcm_report.py LOG FIRST_PC for mailbox validation (0 or 291). The parser rejects stale sequence numbers, bad layouts, inconsistent counters and mismatches on return to A. For a future supervised capture, scripts/matched_report.py DIRECTORY checks PC 0 bytes before reporting PC 1 errors. scripts/norm26.py DIRECTORY checks the selective trace. Validate the device journal separately. Any shutdown error remains a stop condition.

## Build validation

All three host binaries and Hexagon libraries compiled privately. Import sets matched the baseline after sorting both lists under the C locale. The initial matched build introduced __truncsfhf2. It was rejected and replaced by exact integer packing for the bounded input codes. The CPU checker initially produced negative zero after floating-point negation. Negating integer codes before conversion mirrors the C implementation. scripts/check-matched-lanes.py on the final matched build compared all 255 signed codes and 3,072 lanes byte for byte against binary16. The six synthetic parser and numerical tests passed. Successful builds peaked at 48.4°C. These are host-side results.
