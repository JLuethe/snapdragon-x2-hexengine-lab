"""Host-only A/B/A probe derived from the validated trace host and unchanged DSP stub."""
from pathlib import Path
import shutil
import sys

base=Path("local/trace").resolve()
out=Path(sys.argv[1]).resolve()
out.mkdir()
for part in ("dsp","include"):
    (out/part).symlink_to(base/part,target_is_directory=True)
(out/'host').mkdir()
for f in (base/'host').iterdir():
    if f.suffix in ('.c','.h','.sh'):
        shutil.copyfile(f,out/'host'/f.name)
file=out/'host/hex2_main.c'
src=file.read_text()
def edit(a,b):
    global src
    assert src.count(a)==1
    src=src.replace(a,b)
edit("        const char *list = dump_env;", """        rc=1;
        if(n_prompt!=64 || prompt[0]==prompt[1] || strcmp(dump_env,"0,1,0,1,0,1")) goto trace_end;
        const int first_id = prompt[0];
        const char *list = dump_env;""")
edit('            for (unsigned pf = 0; pf <= 1; pf++) {','''            prompt[0] = i/2 == 1 ? prompt[1] : first_id;
            for (unsigned pf = 0; pf <= 1; pf++) {''')
edit('"pc%lu-%u.bin", pc, pf','"run%u-pc%lu-%u.bin", i/2, pc, pf')
file.write_text(src)
