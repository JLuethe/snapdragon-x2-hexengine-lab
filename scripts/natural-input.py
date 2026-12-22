"""Embed two private measured norm rows in a private dump-only DSP test."""
from pathlib import Path
import math
import struct
import sys


def encode(data):
    if len(data)!=6144:
        raise ValueError('expected 1536 lanes')
    floats=struct.unpack('<1536f',data)
    if not all(map(math.isfinite,floats)) or not any(floats):
        raise ValueError('invalid activation')
    halves=struct.pack('<1536e',*floats)
    if struct.pack('<1536f',*struct.unpack('<1536e',halves))!=data:
        raise ValueError('requires exact FP16 values')
    return struct.unpack('<1536H',halves),struct.unpack('<1536I',data)


def generate(root):
    rows=[]
    for case in ('control','prose'):
        p,=Path('local/trace').glob(case+'-286,*/pc286-1.bin')
        rows.append(encode(p.read_bytes()))
    if rows[0]==rows[1]:
        raise ValueError('duplicate rows')
    path=root/'dsp/hex2_vm.c'
    s=path.read_text()
    code='#include <stdint.h>\n'
    for i,(t,name) in enumerate([('uint16_t','lab_half_row'),('uint32_t','lab_float_bits')]):
        code+=f'static const {t} {name}[2][1536] = {{\n'
        for row in rows:
            code+='{'+','.join(str(x)+'U' for x in row[i])+'},\n'
        code+='};\n'
    code+='''static inline float lab_float_row(unsigned row, unsigned k) {
    float v;
    __builtin_memcpy(&v,&lab_float_bits[row][k],sizeof v);
    return v;
}
'''
    for old,new in [('lab_half(lab_code(step->flags, k))','lab_half_row[b][k]'),
                    ('lab_code(step->flags, k) * (1.0f / 128.0f)','lab_float_row(b,k)')]:
        if s.count(old)!=1:
            raise ValueError(old)
        s=s.replace(old,'k < active ? '+new+' : 0')
    anchor='if (dim != 1536U || step->dump_pc > 1U) return AEE_EBADSTATE;'
    if s.count(anchor)!=2:
        raise ValueError('unexpected injection')
    s=s.replace(anchor,anchor+'''
                const unsigned b = !!(step->flags & HEX2_LAB_B);
                const unsigned active = ((step->flags >> 18) & 7U) * 256U;
                if (!active || active > dim) return AEE_EBADSTATE;''')
    path.write_text(code+s)
    path=root/'host/hex2_main.c'
    s=path.read_text()
    mark='const int first_id = prompt[0];'
    if s.count(mark)!=1 or s.count('HEX2_STEP_DUMP | HEX2_LAB_MATCH')!=1:
        raise ValueError('unexpected host')
    s=s.replace(mark,mark+'''
        const char *groups = getenv("X2_PREFIX_BLOCKS");
        if (!groups || groups[0] < '1' || groups[0] > '6' || groups[1]) goto trace_end;
        const uint32_t lab_flags = (uint32_t)(groups[0]-'0') << 18;''')
    path.write_text(s.replace('HEX2_STEP_DUMP | HEX2_LAB_MATCH','HEX2_STEP_DUMP | HEX2_LAB_MATCH | lab_flags'))


if __name__=='__main__':
    generate(Path(sys.argv[1]))
