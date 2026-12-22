"""Validate mailbox observations from the pinned Qwen2.5 A/B/A trace."""
import csv
from pathlib import Path
import sys


def parse(text, first_pc=0, pf_slots=2):
    if pf_slots not in (2,3):
        raise ValueError("unsupported prefill ring")
    pcs = (291,292,296) if first_pc=="residual" else (first_pc,first_pc+1)
    stride = 2*len(pcs)
    lines = [line for line in text.splitlines() if line.startswith("vtcm ")]
    if len(lines) != 3*stride:
        raise ValueError("need all steps")
    rows = []
    extended = len(lines[0].split()) == 17
    for i, line in enumerate(lines):
        fields = line.split()[1:]
        if len(fields) != (16 if extended else 12):
            raise ValueError("mixed or malformed mailbox formats")
        a, pc, pf, seq, grant, ring, slot, count, end, chunks, mask, reused, *extent = map(int, fields)
        if (a, pc, pf) != (i//stride, pcs[i//2 % len(pcs)], i % 2):
            raise ValueError("unexpected step order")
        if not 0 <= seq < 2**32 or (i and seq != (rows[-1][3]+1) % 2**32):
            raise ValueError("missing or stale completion")
        if grant != 8 << 20 or count != (pf_slots if pf else 4):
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
        if extended:
            # Each issued DMA begins at its slot base. Unused slots must be zero.
            for j, size in enumerate(extent):
                if not 0 <= size <= slot or bool(size) != bool(mask & (1 << j)):
                    raise ValueError("slot extent inconsistent with rotation")
            if max(ring+j*slot+size for j,size in enumerate(extent) if size) != end:
                raise ValueError("extent disagrees with DMA end")
            row += tuple(extent)
        if a == 2 and row[9:] != rows[i-2*stride][9:]:
            raise ValueError("A counters changed on return")
        rows.append(row)
    if extended:
        for i, row in enumerate(rows):
            # Same PC and phase in the preceding input, even when values change.
            overlap = None
            if i >= stride:
                prev = rows[i-stride][13:17]
                overlap = sum(min(x,y) for x,y in zip(prev,row[13:17]))
            rows[i] = row + (sum(row[13:17]), overlap)
    return rows


if __name__ == "__main__":
    mode = sys.argv[2] if len(sys.argv)>2 else "0"
    rows = parse(Path(sys.argv[1]).read_text(), mode if mode=="residual" else int(mode),
                 int(sys.argv[3]) if len(sys.argv)>3 else 2)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    header = "input pc prefill sequence grant ring slot count reserved_end dma_end chunks mask reused".split()
    if len(rows[0]) > len(header):
        header += "slot0 slot1 slot2 slot3 distinct_target_bytes previous_input_overlap_bytes".split()
    writer.writerow(header)
    writer.writerows(rows)
