#include "hex2_gguf.h"
#include <inttypes.h>
#include <stdio.h>
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    for (int i = 1; i < argc; ++i) {
        char message[256];
        hex2_gguf_t g;
        if (hex2_gguf_open(argv[i], &g, message, sizeof(message))) {
            fprintf(stderr, "%s\n", message);
            return 1;
        }
        int ok = g.n_tokens && g.n_tensors && g.alignment && !(g.data_offset % g.alignment)
              && hex2_gguf_find(&g, "token_embd.weight") && !hex2_gguf_find(&g, "imaginary.tensor");
        for (uint64_t j = 0; ok && j < g.n_tensors; ++j) {
            const hex2_gguf_tensor_t *t = &g.tensors[j];
            ok = t->offset < g.file_size - g.data_offset && !(t->offset % g.alignment)
              && hex2_gguf_find(&g,t->name)==t;
        }
        printf("vocab=%u tensors=%" PRIu64 " alignment=%u valid=%d\n",
                g.n_tokens,g.n_tensors,g.alignment,ok);
        hex2_gguf_free(&g);
        if (!ok) return 1;
    }
    return 0;
}
