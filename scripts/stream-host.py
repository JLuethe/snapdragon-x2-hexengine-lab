"""Build-time variants of the pinned per-row host path. No RPC required."""
from pathlib import Path
import subprocess
import sys

src=Path('local/second')
pin='9ce915e13ab374f32b5641eaa917db656f88ef1c'
file='host/hex2_costream.c'
text=subprocess.check_output(['git','-C',src,'show',pin+':'+file],text=True)
if text!=(src/file).read_text():
    raise ValueError('changed host')
anchor='    if (wait_export(cs, w, want) != 0) return -1;'
if text.count(anchor)!=2:
    raise ValueError('unexpected worker layout')
hint='''    // Bounded gate and up reads only. No access to the export before acquire.
    if (M == 1 && (int32_t)(__atomic_load_n(&cs->mbox->dsp_evt, __ATOMIC_ACQUIRE) - want) < 0) {
        const uint32_t first = w->tid * CS_GU_CHUNK;
        for (uint32_t row = first; row < first + CS_GU_CHUNK && row < R; ++row) {
            for (size_t b = 0; b < k->grb; b += 64)
                __builtin_prefetch((const uint8_t *)L->gate + row * k->grb + b, 0, 2);
            for (size_t b = 0; b < k->urb; b += 64)
                __builtin_prefetch((const uint8_t *)L->up + row * k->urb + b, 0, 2);
        }
    }
'''
d=Path(sys.argv[1])
for mode in ('control','hint','chunk','both'):
    code=text
    if mode in ('hint','both'):
        code=code.replace(anchor,hint+anchor,1)
    if mode in ('chunk','both'):
        code=code.replace('CS_GU_CHUNK    8U','CS_GU_CHUNK    16U').replace('CS_DN_CHUNK    16U','CS_DN_CHUNK    32U')
        if 'CS_GU_CHUNK    16U' not in code or 'CS_DN_CHUNK    32U' not in code:
            raise ValueError('unexpected chunking')
    code+="\nvoid lab_drain(hex2_cs_t *cs) { wait_count(&cs->rows.exited, cs->rows.started); }\n"
    (d/(mode+'.c')).write_text(code)
