"""Compare packing arithmetic to a CPU-only extract that stops before rpcmem_alloc."""
from pathlib import Path
import subprocess
import tempfile
from address_budget import audit,MIB

def verify():
    source=Path('local/upstream')
    rev=subprocess.check_output(['git','-C',source,'rev-parse','HEAD'],text=True).strip()
    if rev!='9ce915e13ab374f32b5641eaa917db656f88ef1c':
        raise ValueError('wrong checkout')
    text=(source/'host/hex2_main.c').read_text()
    start=text.index('typedef struct {\n    void *base[HEX2_MAX_ARENAS]')
    end=text.index('    if (check_budget(fh, ctx_len, im->mapped_bytes))',start)
    prefix='''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include "hex2_format.h"
'''
    suffix='''
    printf("%u %llu %llu %d\\n", im->n, (unsigned long long)im->mapped_bytes,
           (unsigned long long)kv_size(fh,ctx_len), !check_budget(fh,ctx_len,im->mapped_bytes));
    return 0;
bad:
    return 2;
}
int main(int argc,char **argv) {
    if (argc!=5) return 1;
    int fd=open(argv[1],O_RDONLY);
    struct stat st;
    if(fd<0 || fstat(fd,&st)) return 1;
    void *file=mmap(NULL,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);
    if(file==MAP_FAILED) return 1;
    const hex2_header_t *h=file;
    uint32_t split[128];
    if (h->n_layers>128) return 2;
    uint32_t cpu=lround(atoi(argv[3])*0.01*h->ffn_dim/256.0)*256;
    for(unsigned i=0;i<h->n_layers;i++) split[i]=h->ffn_dim-cpu;
    image_t result;
    return build_image(file,split,atoi(argv[4]),atoi(argv[2]),&result);
}
'''
    with tempfile.TemporaryDirectory(dir='local') as tmp:
        exe=Path(tmp)/'check'
        subprocess.run(['cc','-x','c','-I',source/'include','-','-lm','-o',exe],
                       input=prefix+text[start:end]+suffix,text=True,check=True)
        count=0
        for name,rows in audit(Path('local')).items():
            image='local/one.hex2' if name=='llama' else f'local/{name}/model.hex2'
            for row in rows:
                args=[exe,image,str(row['slots']),str(row['cpu_percent']),str(int(row['full_prefill']))]
                out=subprocess.run(args,check=True,capture_output=True,text=True)
                actual=list(map(int,out.stdout.split()))
                expected=[row['weight_arenas'],row['image_mib']*MIB,row['kv_mib']*MIB,row['within_budget']]
                if actual!=expected:
                    raise ValueError((args,actual,expected))
                count+=1
        print(count,'packing cases matched')

if __name__=='__main__':
    verify()
