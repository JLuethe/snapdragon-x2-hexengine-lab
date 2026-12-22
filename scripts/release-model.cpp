// Deterministic, untrained two-block GGUF. Never reads downloaded weights.
#include "llama.h"
#include "gguf.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <random>
#include <string>
#include <vector>
extern "C" void quantize_row_q4_K_ref(const float*,void*,int64_t);
static void create(const char *file){
    auto ctx=ggml_init({4<<20,nullptr,false});
    auto g=gguf_init_empty();
    gguf_set_val_str(g,"general.architecture","llama");
    gguf_set_val_u32(g,"llama.context_length",128);
    gguf_set_val_u32(g,"llama.embedding_length",256);
    gguf_set_val_u32(g,"llama.attention.head_count",4);
    gguf_set_val_u32(g,"llama.block_count",2);
    gguf_set_val_u32(g,"llama.feed_forward_length",512);
    gguf_set_val_f32(g,"llama.attention.layer_norm_rms_epsilon",1e-5f);
    gguf_set_val_u32(g,"llama.vocab_size",256);
    gguf_set_val_str(g,"tokenizer.ggml.model","none");
    std::mt19937 rng(226);
    auto add=[&](std::string name,int k,int m=1){
        auto w=ggml_new_tensor_2d(ctx,m==1?GGML_TYPE_F32:GGML_TYPE_Q4_K,k,m);
        ggml_set_name(w,(name+".weight").c_str());
        if(m==1)std::fill_n(static_cast<float*>(w->data),k,1.f);
        else{
            std::vector<float> data(k*m);
            for(auto &v:data)v=(int(rng()%2049)-1024)/16384.f;
            quantize_row_q4_K_ref(data.data(),w->data,k*m);
        }
        gguf_add_tensor(g,w);
    };
    add("token_embd",256,256);add("output_norm",256);add("output",256,256);
    for(int i=0;i<2;i++){
        std::string p="blk."+std::to_string(i)+".";
        add(p+"attn_norm",256);add(p+"ffn_norm",256);
        for(auto suffix:{"attn_q","attn_k","attn_v","attn_output"})add(p+suffix,256,256);
        for(auto suffix:{"ffn_up","ffn_gate"})add(p+suffix,256,512);
        add(p+"ffn_down",512,256);
    }
    assert(gguf_write_to_file(g,file,false));
    gguf_free(g);ggml_free(ctx);
}
int main(int argc,char **argv){
    assert(argc==3);
    std::string mode=argv[2];
    llama_backend_init();
    if(mode=="create")create(argv[1]);
    auto p=llama_model_default_params();
    p.n_gpu_layers=0;
    p.load_mode=mode=="copy"?LLAMA_LOAD_MODE_NONE:LLAMA_LOAD_MODE_MMAP;
    p.check_tensors=mode=="validate";
    auto model=llama_model_load_from_file(argv[1],p);
    assert(model);
    auto c=llama_context_default_params();
    c.n_ctx=128;c.n_threads=c.n_threads_batch=1;
    auto ctx=llama_init_from_model(model,c);
    assert(ctx);
    llama_pos pos=0;
    for(int n:{8,1,4,1}){
        llama_token ids[]={17,9,55,3,29,88,7,6};
        auto b=llama_batch_ext_init(ctx);
        for(int i=0;i<n;i++,pos++){
            assert(llama_batch_ext_add_token(b,0,ids[i])==i);
            assert(llama_batch_ext_set_pos(b,i,&pos));
            assert(llama_batch_ext_set_output_logits(b,i,i==n-1));
        }
        assert(llama_process(ctx,LLAMA_PROCESS_TYPE_DECODE,b)==0);
        llama_batch_ext_free(b);
        auto logits=llama_get_logits_ith(ctx,-1);
        assert(logits);
        for(int i=0;i<256;i++){
            assert(std::isfinite(logits[i]));
            printf("%a\n",logits[i]);
        }
    }
    llama_free(ctx);llama_model_free(model);llama_backend_free();
}
