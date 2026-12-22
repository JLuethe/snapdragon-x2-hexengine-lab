// Compare identical shared read-only mappings in separate lifetimes.
#include "release-mapped.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sys/resource.h>
#include <vector>

static long resident(const void *ptr){
    std::ifstream f("/proc/self/smaps");
    std::string line;
    bool match=false;
    while(std::getline(f,line)){
        unsigned long lo,hi;
        long kb;
        if(sscanf(line.c_str(),"%lx-%lx",&lo,&hi)==2)
            match=lo<=uintptr_t(ptr) && uintptr_t(ptr)<hi;
        if(match && sscanf(line.c_str(),"Rss: %ld kB",&kb)==1)return kb;
    }
    return -1;
}

int main(){
    const size_t p=sysconf(_SC_PAGESIZE), pages=4096, size=p*pages;
    assert(p==4096);
    auto f=tmpfile();
    assert(f);
    std::vector<unsigned char> page(p);
    for(size_t i=0;i<pages;i++){
        memset(page.data(),i%251,p);
        assert(fwrite(page.data(),1,p,f)==p);
    }
    assert(fflush(f)==0);
    puts("drop,before_kib,after_kib,reread_kib,reread_minor_faults");
    for(bool drop:{false,true,true,false}){
        auto *data=static_cast<unsigned char *>(mmap(nullptr,size,PROT_READ,MAP_SHARED,fileno(f),0));
        assert(data!=MAP_FAILED);
        auto validate=[&](){
            for(size_t i=0;i<pages;i++){
                memset(page.data(),i%251,p);
                assert(memcmp(data+i*p,page.data(),p)==0);
            }
        };
        validate();
        long before=resident(data);
        if(drop)assert(release_repacked_source(data+1,size-2)==0);
        long after=resident(data);
        assert(before==long(size/1024) && after==(drop?long(2*p/1024):before));
        struct rusage a{},b{};
        getrusage(RUSAGE_SELF,&a);
        validate();
        getrusage(RUSAGE_SELF,&b);
        long reread=resident(data);
        assert(reread==before);
        printf("%d,%ld,%ld,%ld,%ld\n",drop,before,after,reread,b.ru_minflt-a.ru_minflt);
        assert(munmap(data,size)==0);
    }
    fclose(f);
}
