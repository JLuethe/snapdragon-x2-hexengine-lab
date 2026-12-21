// Single synthetic Q6_K down projection. No model load or inference.
#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-cpu.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <vector>
#include <sys/prctl.h>
#include <sys/resource.h>

int main(int argc,char **argv){
    if(argc!=2)return 2;
    if(!strcmp(argv[1],"disable")){
        if(prctl(PR_SET_THP_DISABLE,1,0,0,0))return 3;
    }else if(strcmp(argv[1],"default"))return 2;
    auto reg=ggml_backend_cpu_reg();
    auto dev=ggml_backend_reg_dev_get(reg,0);
    auto extra=reinterpret_cast<ggml_backend_dev_get_extra_bufts_t>(
        ggml_backend_reg_get_proc_address(reg,"ggml_backend_dev_get_extra_bufts"));
    assert(extra);
    auto types=extra(dev);
    while(*types && strcmp(ggml_backend_buft_name(*types),"CPU_REPACK"))++types;
    assert(*types);
    auto ctx=ggml_init({1<<20,nullptr,true});
    auto w=ggml_new_tensor_2d(ctx,GGML_TYPE_Q6_K,12288,4096);
    ggml_set_name(w,"synthetic.ffn_down.weight");
    const auto bytes=ggml_nbytes(w);
    assert(bytes==41287680);
    std::vector<unsigned char> input(bytes,1);
    struct rusage a{},b{};
    getrusage(RUSAGE_SELF,&a);
    auto start=std::chrono::steady_clock::now();
    auto buf=ggml_backend_alloc_ctx_tensors_from_buft(ctx,*types);
    assert(buf && w->extra);
    ggml_backend_tensor_set(w,input.data(),0,bytes);
    double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
    getrusage(RUSAGE_SELF,&b);
    printf("%s,%zu,%.4f,%ld\n",argv[1],bytes,ms,b.ru_minflt-a.ru_minflt);
    ggml_backend_buffer_free(buf);
    ggml_free(ctx);
}
