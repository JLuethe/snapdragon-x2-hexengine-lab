# Host cleanup candidate for HexEngine

**Proposed title**  Unmap CDSP buffers before closing the last FastRPC handle

On Linux X2-90 with the local FastRPC runtime, engine teardown can drop the domain before the host unmaps weights, KV and workspace. Keep the handle through unmap and rpcmem_free. Release the session first as before. The [two-line change](unmap-before-close.patch) preserves the early return on a failed serve_stop.

Apply to 9ce915e with git apply after a clean applicability check. Build two hosts with the same DSP artifact and SDK. With the same 1B model, 128 context slots, two prompt IDs and one generated step, run each under the thermal guard. Compare emitted text, process return, CDSP session status and the per-process FastRPC journal. Avoid comparing journals across unrelated clients.

Expected behavior is successful unmapping before the session domain disappears. The original run logged five unmap failures with 0x6b. The patched run logged zero with unchanged text. There is still a listener shutdown message with 0x8000040d. Test partial initialization and multiple sessions before proposing broader lifecycle guarantees. No firmware, DSP or driver edits are included.

This draft and patch were prepared with AI assistance. An issue search for unmap, munmap and FastRPC found no match on 20 December. Check again before submission.
