"""Compile the actual run_pf_check reporting loop with deterministic mock head IDs."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

prelude = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
static int token;
#define lm_prepare(lm,x) (token = ((x)[0] < (x)[1] ? 11 : 7))
#define lm_argmax(lm,i,out) token
int main(int argc, char **argv) {
    struct fixture { unsigned pf_cap; } fixture = {64}, *d = &fixture;
    const int n=3, dim=2;
    float *a=calloc(6,sizeof(float)), *b=calloc(6,sizeof(float));
    for (int i=0;i<6;i+=2) a[i]=b[i]=1;
    if (argc>1) { a[2]=0; a[3]=1; a[4]=-1; }
'''
with tempfile.TemporaryDirectory() as tmp:
    outputs = []
    for path in sys.argv[1:]:
        source = Path(path).read_text().split('static int run_pf_check(',1)[1]
        start = source.index('double worst =')
        body = source[start:source.index('\n}', start)+2]
        exe = Path(tmp)/'report'
        subprocess.run(['cc','-std=c11','-x','c','-','-lm','-o',exe],
                       input=prelude+body, text=True, check=True)
        def run(detail, args):
            env = os.environ.copy()
            env.pop('HEX2_PF_DETAIL', None)
            if detail is not None:
                env['HEX2_PF_DETAIL'] = detail
            return subprocess.check_output([exe,*args], text=True, env=env)
        outputs.append([[run(value, args) for value in (None,'0','yes','1')]
                        for args in ([],['different'])])
    before, after = outputs
    for a,b in zip(before,after):
        assert a[:3] == b[:3] and b[3].startswith(a[0])
    assert 'no INT8-head disagreement' in after[0][3]
    assert 'row 0 cosine 1.0000000 | worst cosine row 2 | first INT8-head disagreement at row 1 (HMX 11, GEMV 7)' in after[1][3]
    print('Default text, disabled flags, agreement and distinct worst/first rows passed')
