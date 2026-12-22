// Inspect only this process's mappings. Never log addresses or model data.
#include "ggml-backend.h"
#include "ggml-cpu.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <sys/mman.h>
#include <unistd.h>

constexpr size_t bytes = 64u << 20;

static void inspect(const char *kind, void *ptr, const char *stage) {
    std::ifstream maps("/proc/self/smaps");
    std::string line;
    bool hit = false;
    long eligible = -1, huge_kib = -1;
    while (std::getline(maps, line)) {
        unsigned long lo, hi;
        if (sscanf(line.c_str(), "%lx-%lx", &lo, &hi) == 2) {
            auto address = reinterpret_cast<uintptr_t>(ptr);
            hit = lo <= address && address < hi && hi-address >= bytes;
        } else if (hit) {
            if (sscanf(line.c_str(), "THPeligible: %ld", &eligible) == 1) continue;
            if (sscanf(line.c_str(), "AnonHugePages: %ld", &huge_kib) == 1) continue;
            if (line.rfind("VmFlags:",0) == 0 && eligible >= 0 && huge_kib >= 0) {
                std::istringstream fields(line);
                std::string flag;
                bool advised = false;
                while (fields >> flag) advised |= flag == "hg";
                printf("%s,%s,%d,%ld,%ld\n",kind,stage,advised,eligible,huge_kib);
                return;
            }
        }
    }
    std::exit(3);
}

int main(int argc, char **argv) {
    if (argc != 2 || sysconf(_SC_PAGESIZE) != 4096) return 2;
    void *ptr = nullptr;
    ggml_backend_buffer_t arena = nullptr;
    const char *kind = argv[1];
    if (!strcmp(kind,"mmap")) {
        ptr = mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
        if (ptr == MAP_FAILED) return 4;
    } else if (!strcmp(kind,"posix")) {
        if (posix_memalign(&ptr,64,bytes)) return 5;
    } else if (!strcmp(kind,"repack")) {
        auto reg = ggml_backend_cpu_reg();
        auto extra = reinterpret_cast<ggml_backend_dev_get_extra_bufts_t>(
            ggml_backend_reg_get_proc_address(reg,"ggml_backend_dev_get_extra_bufts"));
        if (!extra) return 6;
        auto types = extra(ggml_backend_reg_dev_get(reg,0));
        while (*types && strcmp(ggml_backend_buft_name(*types),"CPU_REPACK")) ++types;
        if (!*types) return 7;
        arena = ggml_backend_buft_alloc_buffer(*types,bytes);
        if (!arena) return 8;
        ptr = ggml_backend_buffer_get_base(arena);
    } else return 9;
    inspect(kind,ptr,"before");
    for (size_t i=0; i<bytes; i+=4096) static_cast<volatile unsigned char *>(ptr)[i] = 1;
    inspect(kind,ptr,"after");
    if (arena) ggml_backend_buffer_free(arena);
    else if (!strcmp(kind,"mmap")) return munmap(ptr,bytes) != 0;
    else free(ptr);
}
