// Fixed 1/32, 1/8, 1/4 or 3/8 element count. Keep one destination arena, allow one source at a time.
#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-cpu.h"
#include <cstring>
#include <vector>

static ggml_context *ctx;
static ggml_backend_buffer_t arena;
static std::vector<ggml_tensor *> weights;
static size_t slot;
static size_t total_bytes;

extern "C" int add_matrix(int k,int m,int bits){
    if(arena || weights.size()>=253 || (bits!=4 && bits!=6) ||
       (k!=2048 && k!=4096 && k!=12288) || m<=0 || m%8 || m>56976)return 1;
    if(!ctx)ctx=ggml_init({1<<20,nullptr,true});
    auto t=ggml_new_tensor_2d(ctx,bits==6?GGML_TYPE_Q6_K:GGML_TYPE_Q4_K,k,m);
    weights.push_back(t);
    return 0;
}
extern "C" int begin_repack(){
    if(arena || weights.size()!=253)return 1;
    size_t size=0;
    for(auto w:weights)size+=ggml_nbytes(w);
    if(size!=145954176 && size!=583816704 && size!=1167633408 && size!=1751450112)return 2;
    total_bytes=size;
    auto reg=ggml_backend_cpu_reg();
    auto extra=reinterpret_cast<ggml_backend_dev_get_extra_bufts_t>(
        ggml_backend_reg_get_proc_address(reg,"ggml_backend_dev_get_extra_bufts"));
    if(!extra)return 3;
    auto types=extra(ggml_backend_reg_dev_get(reg,0));
    while(*types && strcmp(ggml_backend_buft_name(*types),"CPU_REPACK"))++types;
    if(!*types)return 4;
    arena=ggml_backend_alloc_ctx_tensors_from_buft(ctx,*types);
    return arena?0:5;
}
extern "C" int repack_next(void *src,size_t bytes){
    if(!arena || slot>=weights.size() || !src)return 1;
    auto t=weights[slot++];
    if(!t->extra || ggml_nbytes(t)!=bytes)return 2;
    ggml_backend_tensor_set(t,src,0,bytes);
    return 0;
}
extern "C" void release_arena(){
    ggml_backend_buffer_free(arena);
    ggml_free(ctx);
    weights.clear();
    ctx=nullptr;
    arena=nullptr;
    slot=0;
}

#include "release-mapped.h"
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
static const uint8_t *mapping;

static size_t cursor;

static FILE *backing;
extern "C" int source_begin(int disk){
    if(mapping || !arena)return 1;
    FILE *file=nullptr;
    if(disk){
        char path[]="local/scaled-test-XXXXXX";
        int fd=mkstemp(path);
        if(fd<0)return 6;
        if(unlink(path)){close(fd);return 7;}
        file=fdopen(fd,"w+b");
        if(!file)close(fd);
    }else file=tmpfile();
    if(!file)return 2;
    uint8_t block[4096];
    for(size_t i=0;i<sizeof block;i++)block[i]=1+i%113;
    for(size_t i=0;i<total_bytes;i+=sizeof block){
        size_t n=total_bytes-i<sizeof block?total_bytes-i:sizeof block;
        if(fwrite(block,1,n,file)!=n){fclose(file);return 3;}
    }
    if(fflush(file)){fclose(file);return 4;}
    if(disk && fdatasync(fileno(file))){fclose(file);return 8;}
    void *ptr=mmap(nullptr,total_bytes,PROT_READ,MAP_SHARED,fileno(file),0);
    if(ptr==MAP_FAILED){fclose(file);return 5;}
    backing=file;
    mapping=static_cast<const uint8_t *>(ptr);
    cursor=0;
    return 0;
}
extern "C" int source_step(size_t n,int drop){
    if(!mapping || n>total_bytes-cursor)return 1;
    const uint8_t *p=mapping+cursor;
    if(repack_next(const_cast<uint8_t *>(p),n))return 2;
    if(drop && release_repacked_source(p,n))return 3;
    // File advice is restricted to this probe's unlinked private file.
    if(drop==2 && posix_fadvise(fileno(backing),cursor,n,POSIX_FADV_DONTNEED))return 4;
    cursor+=n;
    return 0;
}
extern "C" int source_finish(){
    if(!mapping || cursor!=total_bytes)return 1;
    for(size_t i=0;i<total_bytes;i++)if(mapping[i]!=1+(i%4096)%113)return 2;
    if(munmap(const_cast<uint8_t *>(mapping),total_bytes))return 3;
    fclose(backing);
    mapping=nullptr;
    return 0;
}

// Private test arena only. Leave allocator metadata and adjacent pages untouched.
static int arena_base_pages_from(size_t offset){
    if(!arena || slot || sysconf(_SC_PAGESIZE)!=4096)return 1;
    const auto base=reinterpret_cast<uintptr_t>(ggml_backend_buffer_get_base(arena));
    const size_t size=ggml_backend_buffer_get_size(arena);
    if(!base || size<total_bytes || size>UINTPTR_MAX-base)return 2;
    if(offset>=size || size-offset<8192)return 3;
    const auto first=(base+offset+4095)&~uintptr_t(4095);
    const auto end=(base+size)&~uintptr_t(4095);
    if(end<=first)return 3;
    return madvise(reinterpret_cast<void *>(first),end-first,MADV_NOHUGEPAGE);
}

extern "C" int arena_base_pages(){
    return arena_base_pages_from(0);
}

// Keep the allocator policy on the first three quarters of the packed payload.
// Never force huge pages on a host that has disabled them.
extern "C" int arena_hybrid_pages(){
    return arena_base_pages_from(total_bytes-total_bytes/4);
}

extern "C" const void *packed_data(size_t i,size_t n){
    if(!arena || slot!=253 || i>=slot || ggml_nbytes(weights[i])!=n)return nullptr;
    return weights[i]->data;
}
