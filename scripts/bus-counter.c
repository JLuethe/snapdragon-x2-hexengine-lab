// User-space PMU observations only. Bus events have no architectural byte conversion.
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
int main(int argc,char **argv){
    if(argc<2) return 2;
    FILE *f=fopen("/sys/bus/event_source/devices/armv8_pmuv3/events/bus_access","r");
    unsigned event;
    if(!f || fscanf(f,"event=%x",&event)!=1)return 77;
    fclose(f);
    struct perf_event_attr a={.type=PERF_TYPE_RAW,.size=sizeof(a),.config=event,.disabled=1,
        .exclude_kernel=1,.exclude_hv=1,.inherit=1,
        .read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING};
    int fd=syscall(SYS_perf_event_open,&a,0,-1,-1,PERF_FLAG_FD_CLOEXEC);
    if(fd<0){perror("bus_access unavailable");return 77;}
    if(ioctl(fd,PERF_EVENT_IOC_ENABLE,0))return 3;
    pid_t p=fork();
    if(p<0)return 4;
    if(!p){execvp(argv[1],argv+1);_exit(127);}
    int status;
    while(waitpid(p,&status,0)<0)if(errno!=EINTR)return 5;
    if(ioctl(fd,PERF_EVENT_IOC_DISABLE,0))return 6;
    uint64_t counts[3];
    if(read(fd,counts,sizeof counts)!=sizeof counts || !counts[2])return 7;
    close(fd);
    fprintf(stderr,"bus_access=%llu enabled_ns=%llu running_ns=%llu\n",
        (unsigned long long)counts[0],(unsigned long long)counts[1],(unsigned long long)counts[2]);
    return WIFEXITED(status)?WEXITSTATUS(status):1;
}
