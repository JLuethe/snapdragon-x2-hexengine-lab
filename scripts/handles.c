// Bounded HexEngine lifecycle check. No model loading or execution.
#include <stdio.h>
#include <stdlib.h>
#include <remote.h>
#include <rpcmem.h>
int main(int argc,char **argv) {
    if(argc!=2 || (atoi(argv[1])!=1 && atoi(argv[1])!=2)) return 2;
    const int count=atoi(argv[1]);
    rpcmem_init();
    struct remote_rpc_control_unsigned_module u={.domain=CDSP_DOMAIN_ID,.enable=1};
    int rc=remote_session_control(DSPRPC_CONTROL_UNSIGNED_MODULE,&u,sizeof u);
    remote_handle64 h[2];
    int n=0;
    while(!rc && n<count) {
        rc=remote_handle64_open("file:///libhex2_skel.so?hex2_skel_handle_invoke&_modver=1.0&_dom=cdsp",&h[n]);
        if(!rc) n++;
    }
    printf("opened=%d rc=%d\n",n,rc);
    if(n==2 && h[0]==h[1]) rc=1;
    while(n) {
        int r=remote_handle64_close(h[--n]);
        printf("closed slot=%d rc=%d\n",n,r);
        if(r) rc=r;
    }
    rpcmem_deinit();
    return rc!=0;
}
