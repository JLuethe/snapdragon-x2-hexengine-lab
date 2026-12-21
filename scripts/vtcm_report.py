"""Validate mailbox observations from the pinned Qwen2.5 A/B/A trace."""
import csv
from pathlib import Path
import sys


def parse(text, first_pc=0):
    pcs = (291,292,296) if first_pc=="residual" else (first_pc,first_pc+1)
    stride = 2*len(pcs)
    lines = [line for line in text.splitlines() if line.startswith("vtcm ")]
    if len(lines) != 3*stride:
        raise ValueError("need all steps")
    rows = []
    for i, line in enumerate(lines):
        a, pc, pf, seq, grant, ring, slot, count, end, chunks, mask, reused = map(int, line.split()[1:])
        if (a, pc, pf) != (i//stride, pcs[i//2 % len(pcs)], i % 2):
            raise ValueError("unexpected step order")
        if not 0 <= seq < 2**32 or (i and seq != (rows[-1][3]+1) % 2**32):
            raise ValueError("missing or stale completion")
        if grant != 8 << 20 or count != (2 if pf else 4):
            raise ValueError("unexpected grant or ring size")
        reserved = ring + slot*count
        if ring <= 0 or slot <= 0 or (ring | slot) % 4096 or reserved > grant:
            raise ValueError("invalid VTCM layout")
        if not 0 < chunks < 2**32 or mask != (1 << min(chunks, count))-1 or reused != chunks-mask.bit_count():
            raise ValueError("inconsistent ring rotation")
        if not ring + (mask.bit_count()-1)*slot < end <= ring + mask.bit_count()*slot:
            raise ValueError("invalid weight DMA high-water mark")
        row = (a, pc, pf, seq, grant, ring, slot, count, reserved, end, chunks, mask, reused)
        if i >= 2 and row[4:9] != rows[pf][4:9]:
            raise ValueError("layout changed during session")
        if a == 2 and row[9:] != rows[i-2*stride][9:]:
            raise ValueError("A counters changed on return")
        rows.append(row)
    return rows


if __name__ == "__main__":
    mode = sys.argv[2] if len(sys.argv)>2 else "0"
    rows = parse(Path(sys.argv[1]).read_text(), mode if mode=="residual" else int(mode))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("input pc prefill sequence grant ring slot count reserved_end dma_end chunks mask reused".split())
    writer.writerows(rows)
