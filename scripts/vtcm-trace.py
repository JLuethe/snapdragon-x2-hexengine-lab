"""Add step-local VTCM accounting to a fresh private HexEngine trace build."""
from pathlib import Path
import sys

root = Path(sys.argv[1])


def change(file, anchor, replacement):
    path = root/file
    src = path.read_text()
    if src.count(anchor) != 1:
        raise ValueError(anchor)
    path.write_text(src.replace(anchor, replacement))


change("include/hex2_format.h", "    uint32_t _pad1[28];", """    volatile uint32_t lab_grant, lab_ring, lab_slot, lab_slots;
    volatile uint32_t lab_dma_end, lab_chunks, lab_mask, lab_reused;
    volatile uint32_t lab_extent[4];
    uint32_t _pad1[16];""")
change("dsp/hex2_vm.c", "    s->ring_slots = prefill ? HEX2_PF_RING_SLOTS : HEX2_RING_SLOTS;", """
    s->ring_slots = prefill ? HEX2_PF_RING_SLOTS : HEX2_RING_SLOTS;
    _Static_assert(sizeof(hex2_mbox_t) == 256, "mailbox size");
    hex2_mbox_t *mb = ctx->mbox;
    mb->lab_grant = ctx->vtcm_bytes;
    mb->lab_ring = (uint32_t)(s->ring[0] - ctx->vtcm_base);
    mb->lab_slot = prefill ? ctx->pf.slot_bytes : ctx->slot_bytes;
    mb->lab_slots = s->ring_slots;
    _Static_assert(HEX2_RING_SLOTS == 4 && (HEX2_PF_RING_SLOTS == 2 || HEX2_PF_RING_SLOTS == 3), "ring widths");
    for (unsigned j = 0; j < 4; ++j) mb->lab_extent[j] = 0U;
    mb->lab_dma_end = mb->lab_chunks = mb->lab_mask = mb->lab_reused = 0U;""")
change("dsp/hex2_vm.c", "            s->bytes += ch->bytes;", """            s->bytes += ch->bytes;
            hex2_mbox_t *mb = ctx->mbox;
            uint32_t end = (uint32_t)(s->ring[slot] - ctx->vtcm_base) + ch->bytes;
            if (end > mb->lab_dma_end) mb->lab_dma_end = end;
            if (ch->bytes > mb->lab_extent[slot]) mb->lab_extent[slot] = ch->bytes;
            mb->lab_chunks++;
            if (mb->lab_mask & (1U << slot)) mb->lab_reused++;
            mb->lab_mask |= 1U << slot;""")
change("host/hex2_main.c", "                float row[1536];", r"""                hex2_mbox_t *mb = dsp->mb;
                printf("vtcm %u %lu %u %u %u %u %u %u %u %u %u %u %u %u %u %u\n",
                       i/2, pc, pf, mb->done_seq, mb->lab_grant, mb->lab_ring,
                       mb->lab_slot, mb->lab_slots, mb->lab_dma_end, mb->lab_chunks,
                       mb->lab_mask, mb->lab_reused,
                       mb->lab_extent[0], mb->lab_extent[1], mb->lab_extent[2], mb->lab_extent[3]);
                float row[1536];""")
