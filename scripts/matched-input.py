"""Private PC0/PC1 trace only. Replace the first normalized row on both paths."""
from pathlib import Path
import sys

root = Path(sys.argv[1])


def edit(name, anchor, replacement):
    p = root/name
    s = p.read_text()
    if s.count(anchor) != 1:
        raise ValueError(anchor)
    p.write_text(s.replace(anchor, replacement))


anchor = "/* run_step flags */"
edit("include/hex2_format.h", anchor, anchor + """
#define HEX2_LAB_MATCH (1U << 16)
#define HEX2_LAB_B (1U << 17)
static inline int lab_code(uint32_t flags, uint32_t k) {
    int q = k % 32U ? (int)((k * 73U + 19U) % 253U) - 126 : 127;
    return (flags & HEX2_LAB_B ? -q : q);
}
static inline uint16_t lab_half(int q) {
    if (!q) return 0;
    unsigned mag = (unsigned)(q < 0 ? -q : q);
    unsigned bit = 31U - __builtin_clz(mag);
    return (uint16_t)((q < 0 ? 0x8000U : 0U) | ((bit + 8U) << 10) |
                      ((mag << (10U - bit)) & 1023U));
}""")
edit("host/hex2_main.c", "m, 0U, HEX2_STEP_DUMP, (uint32_t)pc, &qt",
     "m, 0U, HEX2_STEP_DUMP | HEX2_LAB_MATCH | (i/2 == 1 ? HEX2_LAB_B : 0U), (uint32_t)pc, &qt")
for job, store, value in [
    ("PF_NORM", "((uint16_t *)ctx->pf_a)[(k / 32U)*1024U + 2U*(k%32U)]", "lab_half(lab_code(step->flags, k))"),
    ("RMSNORM", "ctx->slot[d_id][k]", "lab_code(step->flags, k) * (1.0f / 128.0f)"),
]:
    anchor = f"            pool_run(&s, HEX2_JOB_{job});"
    edit("dsp/hex2_vm.c", anchor, anchor + """
            if (dump && pc == 0 && (step->flags & HEX2_LAB_MATCH)) {
                if (dim != 1536U || step->dump_pc > 1U) return AEE_EBADSTATE;
                for (uint32_t k = 0; k < dim; ++k)
                    """ + store + """ = """ + value + """;
                __asm__ volatile("syncht" ::: "memory");
            }""")
