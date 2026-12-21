// Inherit each counter across the measured process tree. Report multiplex times explicitly.
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
struct event{const char *name;int fd;};
#define EVENT(x) {#x,-1}
static struct event events[]={EVENT(cpu_cycles),EVENT(inst_retired),EVENT(l1d_cache),
    EVENT(l1d_cache_refill),EVENT(l2d_cache),EVENT(l2d_cache_refill),EVENT(l3d_cache_allocate),
    EVENT(stall_backend_mem),EVENT(mem_access),EVENT(bus_access)};
static int open_event(const char *name){
    char path[256];
    snprintf(path,sizeof path,"/sys/bus/event_source/devices/armv8_pmuv3/events/%s",name);
    FILE *f=fopen(path,"r");
    if(!f)return -1;
    unsigned code;
    int ok=fscanf(f,"event=%x",&code);
    fclose(f);
    if(ok!=1){errno=EINVAL;return -1;}
    struct perf_event_attr a={.type=PERF_TYPE_RAW,.size=sizeof(a),.config=code,.disabled=1,
        .exclude_kernel=1,.exclude_hv=1,.inherit=1,
        .read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING};
    return syscall(SYS_perf_event_open,&a,0,-1,-1,PERF_FLAG_FD_CLOEXEC);
}
int main(int argc,char **argv){
    if(argc<3)return 2;
    FILE *out=fopen(argv[1],"wx");
    if(!out){perror("new output");return 2;}
    const int n=sizeof events/sizeof events[0];
    int live=0;
    for(int i=0;i<n;i++){
        int fd=open_event(events[i].name);
        if(fd<0){perror(events[i].name);continue;}
        events[i].fd=fd;
        if(ioctl(fd,PERF_EVENT_IOC_ENABLE,0))return 3;
        live++;
    }
    if(!live)return 77;
    pid_t child=fork();
    if(child<0)return 4;
    if(!child){execvp(argv[2],argv+2);_exit(127);}
    int status;
    while(waitpid(child,&status,0)<0)if(errno!=EINTR)return 5;
    if(!WIFEXITED(status)||WEXITSTATUS(status))return 6;
    for(int i=0;i<n;i++)
        if(events[i].fd>=0 && ioctl(events[i].fd,PERF_EVENT_IOC_DISABLE,0))return 7;
    fprintf(out,"event,raw,enabled_ns,running_ns,estimated_count\n");
    for(int i=0;i<n;i++){
        int fd=events[i].fd;
        if(fd<0)continue;
        unsigned long long c[3];
        if(read(fd,c,sizeof c)!=sizeof c || !c[2] || c[1]<c[2])return 8;
        fprintf(out,"%s,%llu,%llu,%llu,%.0f\n",events[i].name,c[0],c[1],c[2],(double)c[0]*c[1]/c[2]);
        close(fd);
    }
    return fclose(out)!=0;
}
