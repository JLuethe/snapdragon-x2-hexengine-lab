# Draft eligibility and rollback

[Tokenizer fingerprints](tokenizers.csv) compare ordered vocabulary, special IDs, template and all tokenizer fields. Candidate ordinals are per target.

- Qwen4 IQ4_XS with earlier and updated MTP Q8_0 heads (1, 2) matches metadata. The other target Q5_K_M (4) matches too. Require a compatible hidden-state interface, target recurrent checkpoint, restored accepted prefix and synchronized draft position. A matching tokenizer alone cannot validate a head.
- DFlash2 Q8_0 (3) has the same vocabulary, incomplete special-ID metadata and a different template. Feed target IDs and use target formatting only. The local experimental common/speculative.cpp extracts target layers, trims pending draft KV and retains the deferred boundary embedding for recurrent or hybrid restores. Check that embedding and the first resumed logits on rejection before enabling a new pairing.
- Inkling Q4_K_M and Cascade V2a both differ in vocabulary from Llama 1B Q4_0 (1), Qwen2.5 1.5B Q4_K_M (2) and the earlier Qwen4 MTP head (3). Reject direct token reuse. An n-gram draft over target IDs avoids that mismatch. Restore recurrent state as well as KV or rebuild from the accepted prefix. Inkling's [token 55 regression](https://github.com/JLuethe/a16-inkling-2-mini-base/blob/3de1c4d/benchmarks/SPECULATION.md) blocks snapshot promotion. Cascade rollback is unverified.

## CPU control

The [Qwen2.5 control](../scripts/rollback.cpp) rejects proposals at zero-based offsets 0, 2 and 5, trims the suffix and feeds the correct token. [All six trials](rollback.csv) preserved the winner. Changing every discarded ID while preserving batch geometry left all 151,936 scores identical in each trial. Serial evaluation exactly matched the serial reference. Six-row verification changed every score against serial at offsets 2 and 5. At offset 5 the batched result matched a clean five-row prefix. At offset 2 it differed from a clean two-row prefix. These results implicate batch geometry and do not validate a recurrent model.

The [Qwen4 timing estimate](https://github.com/JLuethe/S16-Qwen4-35B-A3B/blob/b5ccd65/accelerators/DRAFT-CHECK.md) includes scheduling in the verification residual. Isolated verifier timings remain unavailable.
