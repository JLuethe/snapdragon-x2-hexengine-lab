// b12973 CPU observer for the first row of a 64-token prefill only.
#include <cstring>
static bool observe_cpu(ggml_tensor *t,bool ask,void *){
    int il=-1;
    char label[48]={};
    if(std::sscanf(t->name,"%47[^-]-%d",label,&il)!=2 || il<0 || il>=28) return !ask;
    bool selected=false;
    for(auto key:{"attn_norm","Qcur","Kcur","Vcur","ffn_inp","ffn_norm","l_out"})
        selected|=!std::strcmp(label,key);
    if(ask) return selected;
    if(!selected || t->type!=GGML_TYPE_F32 || ggml_nelements(t)<64*256) return true;
    auto path=std::string(std::getenv("X2_TRACE_DIR"))+"/"+t->name;
    if(std::ifstream(path).good()) return true;
    std::ofstream f(path,std::ios::binary);
    int width=(!std::strcmp(label,"Kcur") || !std::strcmp(label,"Vcur"))?256:1536;
    if(t->nb[0]!=4 || ggml_nelements(t)<64*width) std::abort();
    bool sequence=std::strstr(t->name," (reshaped)") && il==0;
    if(sequence) std::fprintf(stderr,"capture %s %ld %ld %ld %ld\n", t->name,t->ne[0],t->ne[1],t->ne[2],t->ne[3]);
    if(!ggml_is_contiguous(t) || ggml_nelements(t)!=64*width) std::abort();
    std::vector<float> chunk(width*(sequence?64:1));
    ggml_backend_tensor_get(t,chunk.data(),0,chunk.size()*4);
    f.write(reinterpret_cast<char*>(chunk.data()),chunk.size()*4);
    f.close();
    if(!f.good()) std::abort();
    return true;
}
