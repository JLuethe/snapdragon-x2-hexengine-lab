// CPU-only full-vocabulary logits for fixed token histories, llama.cpp 5ceda6d.
#include "llama.h"
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <vector>
static void require(bool ok) { if (!ok) throw std::runtime_error("reference failed"); }

int main(int argc, char **argv) {
    require(argc == 4);
    std::ifstream ids(argv[2]);
    std::vector<llama_token> tokens;
    for (int t; ids >> t;) tokens.push_back(t);
    require(ids.eof() && !tokens.empty() && tokens.size() <= 512);
    llama_backend_init();
    auto m = llama_model_default_params();
    m.n_gpu_layers = 0;
    auto model = llama_model_load_from_file(argv[1], m);
    require(model);
    auto c = llama_context_default_params();
    c.n_ctx = 4096;
    c.n_threads = c.n_threads_batch = 6;
    c.offload_kqv = c.op_offload = false;
    c.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    auto ctx = llama_init_from_model(model, c);
    require(ctx);
    auto b = llama_batch_ext_init(ctx);
    require(b);
    const int n = llama_vocab_n_tokens(llama_model_get_vocab(model));
    for (llama_pos i = 0; i < (int)tokens.size(); ++i) {
        require(tokens[i] >= 0 && tokens[i] < n);
        auto j = llama_batch_ext_add_token(b, 0, tokens[i]);
        require(j >= 0 && llama_batch_ext_set_pos(b,j,&i));
        require(llama_batch_ext_set_output_logits(b,j,true));
    }
    require(!llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, b));
    std::ofstream out(argv[3],std::ios::binary);
    for (size_t i = 0; i < tokens.size(); ++i) {
        auto row = llama_get_logits_ith(ctx,i);
        require(row);
        out.write(reinterpret_cast<const char*>(row),n*sizeof(float));
    }
    out.close();
    require(out.good());
    llama_batch_ext_free(b);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
}
