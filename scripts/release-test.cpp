#include "release-mapped.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
int main() {
    const size_t p = sysconf(_SC_PAGESIZE);
    auto f = tmpfile();
    assert(f);
    std::vector<unsigned char> original(5*p);
    for (size_t i=0;i<original.size();i++) original[i]=(i*37+11)%251;
    assert(fwrite(original.data(),1,original.size(),f)==original.size());
    assert(fflush(f)==0);
    auto ptr=static_cast<unsigned char *>(mmap(nullptr,5*p,PROT_READ,MAP_SHARED,fileno(f),0));
    assert(ptr!=MAP_FAILED);
    int tests=0;
    for(size_t off:{0UL,1UL,p-1,p,p+1})for(size_t n:{0UL,1UL,p-1,p,p+1,3*p}){
        assert(memcmp(ptr,original.data(),5*p)==0);
        assert(release_repacked_source(ptr+off,n)==0);
        assert(memcmp(ptr,original.data(),5*p)==0);
        ++tests;
    }
    assert(munmap(ptr,5*p)==0);
    fclose(f);
    printf("read_back_checks=%d\n",tests);
}
