"""Opt-in build diagnostic for the pinned prefill planner."""
from pathlib import Path
import sys
path=Path(sys.argv[1])/'dsp/hex2_vm.c'
s=path.read_text()
anchor='    pl->off_bias = off; off += 4096U;'
write='    hmx_identity_bias(ctx->pf_bias);'
if s.count(anchor)!=1 or s.count(write)!=1 or s.count('ctx->pf_bias')!=2:
    raise ValueError('unexpected bias lifetime')
start=s.index('const uint32_t in_seq = hex2_dmaq_push',s.index('static void hmx_identity_bias'))
end=s.index('for (pc = 0U; pc < s.n_inst;',start)
if write not in s[start:end] or 'ctx->pf_a' in s[start:end]:
    raise ValueError('unexpected prefill initialization')
path.write_text(s.replace(anchor,'''    // The 256-byte identity table is consumed by mxmem2 before the
    // first activation pack. X, KV and weight DMA have separate buffers.
    if (off - pl->off_a < 4096U) return -1;
    pl->off_bias = pl->off_a;'''))
