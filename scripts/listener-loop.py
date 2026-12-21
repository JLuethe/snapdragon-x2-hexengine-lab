"""Run the pinned listener loop through eventfd notification without a DSP library."""
from pathlib import Path
import subprocess
import sys
import tempfile

pin = "cee3789f0dad7238908acf3c6fded7d17a71ba6a"
stub = r"""
#include <stdarg.h>
static struct handle_list session;
static int missing, verifies, errors, stops, calls, dispatches, reply, style;
static int events, delivered, close107, absent107, badstate, failed_retry, stop_count;
static int confirmed, last_close, exit_rc, close_during_callback, reason, deinit_count, missing_count;
static struct handle_list *hlist_lookup(int d) {
    assert(d == 0);
    return missing ? NULL : &session;
}
void set_thread_context(int d) { assert(d == 0); }
static void capture(int priority, const char *fmt, ...) {
    char line[512];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(line,sizeof(line),fmt,ap);
    va_end(ap);
    if(strstr(line,"listener_acquire ")) {
        assert(!reason && !verifies);
        if(strstr(line,"listener_acquire domain=0 reason=deinit")) reason=1;
        else if(strstr(line,"listener_acquire domain=0 reason=missing")) reason=2;
        else abort();
    }
    if(strstr(line,":error: 107:")) {
        assert(!OBSERVE || reason);
        verifies++;
    }
}
#undef syslog
#define syslog capture
#undef FARF
#define FARF(level,fmt,...) do { \
    if(!strcmp(#level,"ERROR")) errors++; \
    if(strstr(fmt,"during confirmed last close")) confirmed++; \
    if(strstr(fmt,"Listener stopping during deinit")) stops++; \
} while(0)
#define IS_VALID_TEST_DOMAIN(d) ((d)==0)
#undef IS_VALID_EFFECTIVE_DOMAIN_ID
#define IS_VALID_EFFECTIVE_DOMAIN_ID IS_VALID_TEST_DOMAIN
#define adsp_listener_next2(a,b,c,d,e,f,g,h,i,j) next(0,g)
#define adsp_listener1_next2(z,a,b,c,d,e,f,g,h,i,j) next(1,g)
#define adsp_listener1_get_in_bufs2(...) (abort(),-1)
#define adsp_listener_get_in_bufs2(...) (abort(),-1)
static int next(int mode, uint32_t *sc) {
    assert(mode == style && ++calls<=3);
    *sc=0;
    if(calls==1) return reply;
    if(close_during_callback) {
        assert(session.ref==2 && calls==2);
        return 0;
    }
    return DSP_AEE_EOFFSET + AEE_EBADSTATE;
}
int mod_table_invoke(remote_handle h, uint32_t sc, remote_arg *args) {
    assert(session.ref==3 && !sc);
    if(close_during_callback) {
        pthread_mutex_lock(&session.mut);
        session.state=FASTRPC_DOMAIN_STATE_DEINIT;
        pthread_mutex_unlock(&session.mut);
    }
    ++dispatches;
    return 0;
}
void *rpcmem_alloc_internal(int h, uint32_t flags, size_t size) { abort(); }
void rpcmem_free_internal(void *p) { abort(); }
"""
driver = r"""
static void run(int closing, int absent, int response) {
    listener_config me={0};
    me.eventfd=eventfd(0,EFD_NONBLOCK|EFD_CLOEXEC);
    assert(me.eventfd>=0);
    me.adsp_listener1_handle = style ? 123 : INVALID_HANDLE;
    session.state=FASTRPC_DOMAIN_STATE_INIT;
    assert(!fastrpc_session_get(0) && !fastrpc_session_get(0));
    missing=absent;
    if(closing) session.state=FASTRPC_DOMAIN_STATE_DEINIT;
    calls=dispatches=errors=stops=verifies=reason=0;
    reply=response;
#if LAST
    if(last_close) begin_listener_close(&session,last_close==1);
    int before=confirmed;
#endif
    listener(&me);
#if LAST
    if(last_close) {
        int expected=last_close==1 && response==0;
        assert(session.listener_badstate_pending==expected);
        finish_listener_close(&session,0,exit_rc);
        assert(confirmed-before==(expected && !exit_rc));
        assert(!session.listener_badstate_pending && !session.last_close_pending);
        assert(session.state==FASTRPC_DOMAIN_STATE_DEINIT);
    }
#endif
    eventfd_t v;
    assert(!eventfd_read(me.eventfd,&v) && v==0xff);
    assert(eventfd_read(me.eventfd,&v)==-1 && errno==EAGAIN);
    assert(me.adsp_listener1_handle==INVALID_HANDLE);
    assert(!close(me.eventfd));
    assert(session.ref==2);
    ++events;
    delivered+=dispatches;
    stop_count+=stops;
    if(absent) absent107+=verifies;
    else close107+=verifies;
    if(response==70) failed_retry+=errors;
    if(response==DSP_AEE_EOFFSET+AEE_EBADSTATE) badstate+=errors;
    int at_close=closing || close_during_callback;
    assert(reason==(OBSERVE && !response ? (absent ? 2 : at_close) : 0));
    deinit_count+=reason==1;
    missing_count+=reason==2;
    assert(stops==(PATCHED && at_close && !response && !absent));
    assert(verifies==(!response && (absent || (at_close && !PATCHED))));
    assert(dispatches==(!response && !closing && !absent));
    if(last_close==1) assert(errors==((response!=0)+(exit_rc!=0)));
    else assert(errors==(!at_close && !absent));
    assert(calls==1+dispatches+(response==70));
    missing=0;
    assert(fastrpc_session_put(0)==1 && !fastrpc_session_put(0));
}
int main(void) {
    assert(!pthread_mutex_init(&session.mut,NULL));
    for(style=0;style<=1;style++)
        for(int i=0;i<100;i++){
            run(1,0,0);
            run(0,0,0);
            run(0,1,0);
            run(0,0,DSP_AEE_EOFFSET+AEE_EBADSTATE);
            run(0,0,70);
            close_during_callback=1;
            run(0,0,0);
            close_during_callback=0;
#if LAST
            last_close=1;
            run(0,0,0); // good reply followed by bad state, successful exit
            exit_rc=70;
            run(0,0,0); // failed process exit must still report the problem
            exit_rc=0;
            run(0,0,70); // retry failures are not deliberate stops
            run(0,0,DSP_AEE_EOFFSET+AEE_EBADSTATE); // no successful reply
            last_close=2;
            run(0,0,0); // cleanup other than last handle
            last_close=0;
#endif
        }
    assert(!pthread_mutex_destroy(&session.mut));
#if LAST
    assert(confirmed==200);
    fprintf(stderr,"confirmed last-close stops: %d\n",confirmed);
#endif
    printf("%s,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",LAST?"last-close":OBSERVE?"observe":PATCHED?"candidate":"baseline",events,
           delivered,close107,absent107,badstate,failed_retry,stop_count,deinit_count,missing_count);
}
"""

def segment(text, start, stop):
    a = text.index(start)
    return text[a:text.index(stop,a)]


with tempfile.TemporaryDirectory() as folder:
    tree = Path(folder)
    archive = subprocess.check_output(['git','-C',sys.argv[1],'archive',pin,'src/listener_android.c',
                                       'src/fastrpc_apps_user.c','inc'])
    subprocess.run(['tar','-xf','-','-C',tree],input=archive,check=True)
    print('variant,notifications,dispatches,closing_107,missing_107,bad_state,retry_failure,deinit_stops,deinit_seen,missing_seen',flush=True)
    last = sys.argv[2:] == ['--last-close']
    for patched, observe in ([(1,0)] if last else [(0,0),(1,0),(0,1)]):
        if patched:
            subprocess.run(['patch','-s','--fuzz=0','-p1','-d',tree],
                           input=Path('patches/listener-deinit.patch').read_bytes(),check=True)
        if last:
            subprocess.run(['patch','-s','--fuzz=0','-p1','-d',tree],
                           input=Path('patches/listener-last-close.patch').read_bytes(),check=True)
        if observe:
            subprocess.run(['patch','-s','--fuzz=0','-p1','-d',tree],
                           input=Path('patches/listener-observe.patch').read_bytes(),check=True)
        loop = (tree/'src/listener_android.c').read_text()
        user = (tree/'src/fastrpc_apps_user.c').read_text()
        code = loop[:loop.index('DECLARE_HASH_TABLE(listener')] + stub
        code += segment(user,'int fastrpc_session_get(int domain) {','int fastrpc_session_dev(')
        code += segment(user,'bool is_process_exiting(int domain) {','\n}')+'\n}\n'
        if last:
            code += segment(user,'static void begin_listener_close(', 'static void domain_deinit(int domain, bool last_close) {')
        code += segment(loop,'#define RPC_FREEIF','extern int apps_remotectl_skel_invoke') + driver
        exe = tree/'check'
        subprocess.run(['cc','-std=gnu11','-O1','-pthread','-DLE_ENABLE','-DUSE_SYSLOG',
                        '-DENABLE_UPSTREAM_DRIVER_INTERFACE','-DDEFAULT_DOMAIN_ID=3',
                        f'-DLAST={int(last)}',f'-DPATCHED={patched}',f'-DOBSERVE={observe}','-I',tree/'inc','-x','c','-','-o',exe],
                       input=code,text=True,check=True)
        subprocess.run([exe],timeout=8,check=True)
