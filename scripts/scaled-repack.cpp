// Fixed 1/32 element count. Keep one destination arena, allow one source at a time.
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

extern "C" int add_matrix(int k,int m,int bits){
    if(arena || weights.size()>=253 || (bits!=4 && bits!=6) ||
       (k!=2048 && k!=4096 && k!=12288) || m<=0 || m%8 || m>9496)return 1;
    if(!ctx)ctx=ggml_init({1<<20,nullptr,true});
    auto t=ggml_new_tensor_2d(ctx,bits==6?GGML_TYPE_Q6_K:GGML_TYPE_Q4_K,k,m);
    weights.push_back(t);
    return 0;
}
extern "C" int begin_repack(){
    if(arena || weights.size()!=253)return 1;
    size_t size=0;
    for(auto w:weights)size+=ggml_nbytes(w);
    if(size!=145954176)return 2;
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
