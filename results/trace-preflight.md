# Qwen2.5 supervised trace preparation

Hardware remains stopped after the listener error. These are build and offline checks. N092–094 still require real captures.

## Reference check

[Six archived first rows](norm26.csv) use the saved block 26 post-attention residual at PC 291, GGUF normalization gain and model epsilon. The [independent reference](../scripts/norm26.py) matched all 4,608 prefill normalization values at PC 292 after rounding the CPU result to FP16. Decode differed by at most 3.82e−6. Each path used its own residual. This bounds the normalization error on these rows without comparing unequal incoming residuals. It does not establish the effect of the selective activation quantizer.

## Isolated builds

Use the pinned 9ce915e checkout in local/second, the validated local/trace host, saved import list and the SDK variables from the lab build. Under the isolated runner use two small cores, 3 GiB memory ceiling, 1 GiB growth and 210 seconds per build. Invoke bash scripts/build-vtcm.sh NEW_DIRECTORY MODE once per fresh directory. Only the private build directory receives the generated library.

- ring uses PCs 0 and 1 on A/B/A. The probe repurposes twelve padding words in the extended build (eight originally) within the DSP mailbox cache line. It records the memory grant, ring offset, slot bytes and count, end of the highest issued weight transfer, number of chunks, slot mask and reuse count. The reservation includes space for every slot. Issued DMA extent excludes other VTCM users and does not establish physical traffic or live peak occupancy. The instrumentation adds overhead and should stay out of timing runs.
- selective applies the existing layer26 patch and captures PCs 291 and 292. Compare against the reference with round-half-away in groups of 256 followed by FP16 storage on prefill. Decode uses the unmodified reference. Check intermediate vectors directly before revisiting final logits.
- matched replaces only the first normalized row for debug dumps at PCs 0 and 1. Each 32-value block has maximum absolute code 127 with scale 1/128. Both Q8 grouping sizes and FP16 can represent the same input. B negates A. Compare projection outputs including bias against CPU. Other rows, batch shape, weight decoding and backend arithmetic may still differ.

Use scripts/vtcm_report.py LOG FIRST_PC for mailbox validation (0 or 291). The parser rejects stale sequence numbers, bad layouts, inconsistent counters and mismatches on return to A. For a future supervised capture, scripts/matched_report.py DIRECTORY checks PC 0 bytes before reporting PC 1 errors. scripts/norm26.py DIRECTORY checks the selective trace. Validate the device journal separately. Any shutdown error remains a stop condition.

## Build validation

All three host binaries and Hexagon libraries compiled privately. Import sets matched the baseline after sorting both lists under the C locale. The initial matched build introduced __truncsfhf2. It was rejected and replaced by exact integer packing for the bounded input codes. The CPU checker initially produced negative zero after floating-point negation. Negating integer codes before conversion mirrors the C implementation. scripts/check-matched-lanes.py on the final matched build compared all 255 signed codes and 3,072 lanes byte for byte against binary16. The six synthetic parser and numerical tests passed. Successful builds peaked at 48.4°C. These are host-side results.

## Block 26 output check

The optional residual build applies the same selective patch and records PC 296 after PCs 291 and 292. The three host indices for input selection, filenames and mailbox labels advance together after the third PC. A strict list check restricts this mode to 291,292,296 repeated three times. Each PC requires separate M=1 and M=64 prefix evaluations. This means 18 steps in one session, with no claim that all three vectors come from a single forward pass. The previous two-PC builds retain their shorter limits.

For offline reproduction follow the private build procedure above with mode residual. Run the checks through the same isolated CPU runner.

```bash
bash scripts/isolated-run.sh "$N/residual-tests" 3 1 45 taskset -c 0 uclampset -m 0 -M 380 \
  bash -ec 'local/py/bin/python scripts/test_vtcm_report.py
            local/py/bin/python scripts/test_matched.py
            local/py/bin/python scripts/check-residual.py'
```

The [CPU check](../scripts/check-residual.py) used synthetic mailbox values around previously recorded unpatched control, code and control vectors. It rejected a missing step, wrong mailbox PC, wrong trace PC, altered repeat and truncated vector. The [report](../scripts/residual_report.py) detected 1,529 and 1,528 prefill differences against the selective normalization formula. Decode had zero differences. Given the actual stored normalizations, predicted block outputs were within 0.089 L2. Substituting the selective CPU normalization raised these differences to 434.61 and 564.40 as expected for unpatched data. The six existing tests passed and the earlier 39-row CPU replay reproduced byte for byte. Peak 41.7°C for the private build and 37.0°C for analysis.

No live test has been performed with this module. After supervised clearance and successful shorter diagnostics, use scripts/vtcm_report.py LOG residual and scripts/residual_report.py DIRECTORY on a completed capture. Check the device journal separately even on exit zero. Compare the PC 296 errors conditioned on recorded PC 292 and independently reconstructed PC 292. A clean PC 292 result with high error in both PC 296 columns points to the subsequent feed-forward operations or replay assumptions. Preserve raw vectors privately.

## Weight ring reuse across inputs

The original weight DMA end address includes unused gaps before the last active slot. The extended ring build stores four additional per-slot maxima in the same 256-byte mailbox. The pinned VM starts each weight transfer at its slot base. The sum of those maxima therefore counts distinct destination bytes targeted in a step. For each PC and phase, the sum of the smaller extent in each corresponding slot across successive inputs counts destination bytes targeted by both steps. The first input has no previous overlap value. This metric covers address reuse within one fixed allocation. It cannot establish that cached weights survived, count physical bus traffic or characterize other VTCM users.

The parser accepts older traces without inferring overlap. It rejects mixed formats, impossible extents, disagreement with the recorded DMA end, and changed A extents on return. In a synthetic test, both steps had the same maximum address but targeted 8,818 and 8,718 distinct bytes, with 8,518 in common. Seven tests passed including partial rings and sequence wraparound.

The extended ring host and DSP library built privately and passed the import check at 37.8°C peak. SHA-256 for host and DSP respectively:

```
ca147514466bf4a9620d94b6a3008313fe5526d3bf87eed1a939d3517a9c00ae
3b93e2373642d922ad3469cc16561eed96a12a62fd9bcecde355a998a858d96c
```

No device session was started. Use the host and library from the same build only.
