"""Compile the generated lane helpers on the CPU and check every allowed code."""
import subprocess
import sys
import tempfile
from pathlib import Path
from matched_report import lane, np

header = (Path(sys.argv[1])/'include/hex2_format.h').read_text()
helpers = header[header.index('#define HEX2_LAB_MATCH'):header.index('#define HEX2_STEP_DUMP')]
code = '#include <stdint.h>\n#include <stdio.h>\n' + helpers + r"""
int main(void) {
    for (int i=-127; i<=127; ++i) {
        uint16_t x=lab_half(i);
        if (fwrite(&x,sizeof(x),1,stdout)!=1) return 1;
    }
    for (unsigned b=0;b<2;b++) for (unsigned i=0;i<1536;i++) {
        uint16_t x=lab_half(lab_code(b ? HEX2_LAB_B : 0,i));
        if (fwrite(&x,sizeof(x),1,stdout)!=1) return 1;
    }
}
"""
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'codes'
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Werror','-x','c','-','-o',exe],
                   input=code,text=True,check=True)
    raw = subprocess.check_output([exe])
    expected = np.concatenate((np.arange(-127,128)/128, lane(0), lane(1))).astype('<f2')
    if raw != expected.tobytes():
        raise ValueError("half encoding mismatch")
    print("255 codes and 3072 lanes matched binary16")
