// b12973, CPU or HTP0. Emit one token per line for the common wall timer.
#include "llama.h"
#include "ggml-backend.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>
static void check(bool ok) { if (!ok) throw std::runtime_error("greedy probe"); }

#include "trace-cpu.h"
int main(int argc,char **argv) {
    check(argc==6);
    bool htp=std::string(argv[3])=="htp";
    if(htp) ggml_backend_load_all_from_path(std::getenv("LAB_LIB"));
    llama_backend_init();
    auto m=llama_model_default_params();
    auto dev=htp?ggml_backend_dev_by_name("HTP0"):nullptr;
    check(htp?dev!=nullptr:std::string(argv[3])=="cpu");
    ggml_backend_dev_t devices[]={dev,nullptr};
    m.devices=devices;
    m.n_gpu_layers=htp?99:0;
    auto model=llama_model_load_from_file(argv[1],m);
    check(model);
    auto v=llama_model_get_vocab(model);
    int width=llama_vocab_n_tokens(v);
    auto c=llama_context_default_params();
    c.n_ctx=4096;
    c.n_batch=c.n_ubatch=512;
    c.n_threads=c.n_threads_batch=12;
    c.offload_kqv=c.op_offload=htp;
    c.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_ENABLED;
    if(std::string(argv[5])=="q8") c.type_k=c.type_v=GGML_TYPE_Q8_0;
    else check(std::string(argv[5])=="f16");
    if (std::getenv("X2_TRACE_DIR")) c.cb_eval=observe_cpu;
    auto ctx=llama_init_from_model(model,c);
    check(ctx);
    auto b=llama_batch_ext_init(ctx);
    check(b);
    std::ifstream f(argv[2]);
    std::vector<llama_token> ids;
    for (int id;f>>id;) {
        check(id>=0 && id<width);
        ids.push_back(id);
    }
    int steps=std::stoi(argv[4]);
    check(f.eof() && !ids.empty() && ids.size()<=512 && steps>0 && steps<=64);
    std::puts("ready");std::fflush(stdout);
    for(;;) {
        int cmd=std::getchar();
        if(cmd=='b') {
            int count=0;
            check(std::scanf("%d",&count)==1 && count>0 && count<=512);
            ids.resize(count);
            for(auto &id:ids) {
                int value=-1;
                check(std::scanf("%d",&value)==1 && value>=0 && value<width);
                id=value;
            }
        } else if(cmd!='g') break;
        llama_memory_clear(llama_get_memory(ctx),true);
        llama_pos pos=0;
        int tok=-1;
        for(int i=0;i<=steps;i++) {
            llama_batch_ext_clear(b);
            int count=i?1:int(ids.size());
            for(int j=0;j<count;j++,pos++) {
                int r=llama_batch_ext_add_token(b,0,i?tok:ids[j]);
                check(r>=0 && llama_batch_ext_set_pos(b,r,&pos) &&
                      llama_batch_ext_set_output_logits(b,r,j+1==count));
            }
            check(!llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,b));
            auto scores=llama_get_logits_ith(ctx,count-1);
            check(scores);
            if (auto path=std::getenv("X2_CAPTURE")) {
                std::ofstream out(path,std::ios::binary | std::ios::app);
                out.write(reinterpret_cast<const char*>(scores),width*sizeof(float));
                out.close(); check(out.good());
            }
            auto best=std::max_element(scores,scores+width);
            check(std::isfinite(*best));
            tok=int(best-scores);
            if(llama_vocab_is_eog(v,tok)) break;
            std::printf("%d\n",tok);std::fflush(stdout);
        }
        std::puts("done");std::fflush(stdout);
    }
    llama_batch_ext_free(b);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
}
