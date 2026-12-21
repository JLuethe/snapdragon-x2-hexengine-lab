// Force rejection at three positions. Compare complete next logits with a clean history.
#include "llama.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

using IDs=std::vector<llama_token>;
static void check(bool ok){if(!ok) std::abort();}
int main(int argc,char **argv){
    check(argc==2);
    llama_backend_init();
    auto mp=llama_model_default_params();
    mp.n_gpu_layers=0;
    auto model=llama_model_load_from_file(argv[1],mp);
    check(model);
    auto params=llama_context_default_params();
    params.n_ctx=params.n_batch=params.n_ubatch=128;
    params.n_threads=params.n_threads_batch=2;
    params.offload_kqv=params.op_offload=false;
    auto ctx=llama_init_from_model(model,params);
    check(ctx);
    auto memory=llama_get_memory(ctx);
    auto batch=llama_batch_ext_init(ctx);
    check(batch && memory);
    int width=llama_vocab_n_tokens(llama_model_get_vocab(model));
    auto forward=[&](const IDs &ids,int pos){
        llama_batch_ext_clear(batch);
        for(auto id:ids){
            int idx=llama_batch_ext_add_token(batch,0,id);
            check(idx>=0 && llama_batch_ext_set_pos(batch,idx,&pos));
            check(llama_batch_ext_set_output_logits(batch,idx,true));
            ++pos;
        }
        check(!llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,batch));
        check(llama_memory_seq_pos_max(memory,0)==pos-1);
        auto x=llama_get_logits_ith(ctx,int(ids.size())-1);
        check(x && std::all_of(x,x+width,[](float f){return std::isfinite(f);}));
        return std::vector<float>(x,x+width);
    };
    IDs input={120,567,89,101,132,431,655,11,98,88,155,42,243,87,44,98};
    int start=int(input.size());
    auto scores=forward(input,0);
    IDs correct;
    std::vector<std::vector<float>> reference;
    for(int i=0;i<6;i++){
        auto id=llama_token(std::max_element(scores.begin(),scores.end())-scores.begin());
        correct.push_back(id);
        scores=forward({id},start+i);
        reference.push_back(scores);
    }
    puts("position,batch,changed,max_abs,nmse,winner_equal,changed_vs_clean_batch,changed_vs_other_suffix");
    for(int reject:{0,2,5})for(int batched:{0,1}){
        llama_memory_clear(memory,true);
        forward(input,0);
        auto draft=correct;
        draft[reject]=(draft[reject]+1)%width;
        if(batched)forward(draft,start);
        else for(int i=0;i<6;i++)forward({draft[i]},start+i);
        check(llama_memory_seq_rm(memory,0,start+reject,-1));
        check(llama_memory_seq_pos_max(memory,0)==start+reject-1);
        auto actual=forward({correct[reject]},start+reject);
        llama_memory_clear(memory,true);
        forward(input,0);
        if(reject)forward(IDs(correct.begin(),correct.begin()+reject),start);
        auto clean=forward({correct[reject]},start+reject);
        int clean_diff=0;
        for(int i=0;i<width;i++)clean_diff+=actual[i]!=clean[i];
        // Keep the six-token batch geometry while changing every discarded token.
        llama_memory_clear(memory,true);
        forward(input,0);
        for(int i=reject;i<6;i++)draft[i]=(correct[i]+17)%width;
        if(batched)forward(draft,start);
        else for(int i=0;i<6;i++)forward({draft[i]},start+i);
        check(llama_memory_seq_rm(memory,0,start+reject,-1));
        auto other=forward({correct[reject]},start+reject);
        int suffix_diff=0;
        for(int i=0;i<width;i++)suffix_diff+=actual[i]!=other[i];
        auto &ref=reference[reject];
        int changed=0;
        double peak=0,err=0,power=0;
        for(int i=0;i<width;i++){
            double d=double(actual[i])-ref[i];
            changed+=d!=0; peak=std::max(peak,std::abs(d));err+=d*d;power+=double(ref[i])*ref[i];
        }
        auto winner=[](const auto &v){return std::max_element(v.begin(),v.end())-v.begin();};
        printf("%d,%d,%d,%.8g,%.8g,%d,%d,%d\n",reject,batched,changed,peak,err/power,winner(actual)==winner(ref),clean_diff,suffix_diff);
        fflush(stdout);
    }
    llama_batch_ext_free(batch);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
}
