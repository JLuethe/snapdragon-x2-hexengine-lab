// Persistent CPU workers. Synthetic single-split events in shared host memory.
#include "hex2_costream.h"
#include "hex2_quant.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>
extern void lab_drain(hex2_cs_t *);
extern void quantize_row_q4_K_ref(const float*,void*,int64_t);
enum { D=1536,R=1280 };
static double now(void){
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC,&ts);
    return ts.tv_sec*1e6+ts.tv_nsec/1e3;
}
int main(int argc,char **argv){
    assert(argc==3);
    unsigned delay=atoi(argv[1]);
    FILE *file=fopen(argv[2],"wbx");
    assert(file);
    static _Alignas(128) hex2_mbox_t m;
    static float x[D],out[D],weights[D*R];
    static _Alignas(128) unsigned char w[3][D*R/256*144];
    srand(285);
    for(int j=0;j<3;j++){
        for(int i=0;i<D*R;i++)weights[i]=(rand()%2049-1024)/32768.f;
        quantize_row_q4_K_ref(weights,w[j],D*R);
    }
    int cpus[]={6,7,8,9};
    hex2_cs_layer_t layer={w[0],w[1],w[2],HEX2_T_Q4_K,HEX2_T_Q4_K,HEX2_T_Q4_K,R};
    hex2_cs_t *cs=hex2_cs_create(4,cpus,D,1,1,NULL,&layer,1,&m,x,out);
    assert(cs);
    puts("step,delay_us,elapsed_us,after_signal_us");
    for(unsigned seq=1;seq<=132;seq++){
        for(int i=0;i<D;i++)x[i]=(rand()%2049-1024)/1024.f;
        memset(out,255,sizeof out);
        double start=now();
        hex2_cs_begin(cs,1,seq);
        double due=now()+delay;
        while(now()<due){}
        double signal=now();
        __atomic_store_n(&m.dsp_evt,seq,__ATOMIC_RELEASE);
        assert(!hex2_cs_finish(cs));
        while(__atomic_load_n(&m.cpu_evt,__ATOMIC_ACQUIRE)!=seq){}
        double end=now();
        lab_drain(cs);
        for(int i=0;i<D;i++)assert(isfinite(out[i]));
        assert(fwrite(out,sizeof out,1,file)==1);
        if(seq>4)printf("%u,%u,%.3f,%.3f\n",seq-4,delay,end-start,end-signal);
    }
    assert(fclose(file)==0);
    hex2_cs_destroy(cs);
}
