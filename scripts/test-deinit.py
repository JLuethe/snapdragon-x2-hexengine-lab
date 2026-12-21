"""Exercise the pinned listener wake and reference paths without opening a DSP."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
rev = "cee3789f0dad7238908acf3c6fded7d17a71ba6a"


def extract(patched):
    def read(name):
        if patched:
            return (root / name).read_text()
        return subprocess.check_output(["git", "-C", sys.argv[2], "show", rev + ":" + name], text=True)

    user = read("src/fastrpc_apps_user.c")
    listener = read("src/listener_android.c")
    header = read("inc/fastrpc_common.h")
    start = user.index("int fastrpc_session_get(int domain) {")
    end = user.index("\n}", user.index("int fastrpc_session_put(int domain) {", start))
    ref = user[start:end + 2]
    start = listener.index("    if (me->adsp_listener1_handle", listener.index("FASTRPC_PUT_REF(domain)"))
    end = listener.index("    if (__builtin_smul_overflow", start)
    wake = listener[start:end]
    macros = header[header.index("#define FASTRPC_GET_REF"):].split("/**", 1)[0]
    return macros + "\n" + ref, wake


prefix = r"""
#define _XOPEN_SOURCE 700
#include <assert.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
enum { AEE_SUCCESS=0, AEE_ENOTINITIALIZED=107, FASTRPC_DOMAIN_STATE_DEINIT=3,
       AEE_EINTERRUPTED=4, DSP_AEE_EOFFSET=1000, AEE_EBADSTATE=13, INVALID_HANDLE=-1 };
struct handle_list { pthread_mutex_t mut; int state,ref; };
static struct handle_list session[2];
static struct handle_list *hlist_lookup(int d) {return d>=0 && d<2 ? session+d : NULL;}
static void set_thread_context(int d) { assert(d>=0); }
#define FARF(...) ((void)0)
#define VERIFY(test) do { if(!(test)) goto bail; } while(0)
int fastrpc_listener_get(int, bool *);
"""
driver = r"""
static int calls, first, second, dispatched;
static int next(void) {
    assert(calls < 2);
    return calls++ ? second : first;
}
#define __QAIC_HEADER(name) stub
#define stub(...) next()
static int wake(int domain, int handle, int rc1, int rc2) {
    struct {int adsp_listener1_handle;} config={handle}, *me=&config;
    int ref=0, result=0, ctx=0, nErr=0;
    first=rc1; second=rc2; calls=dispatched=0;
invoke:
    (void)result; (void)ctx;
    FASTRPC_PUT_REF(domain);
"""
suffix = r"""
    assert(ref==1);
    dispatched++;
    FASTRPC_PUT_REF(domain);
bail:
    assert(!ref);
    return nErr;
}

static pthread_barrier_t gate;
static void meet(void) {
    int rc=pthread_barrier_wait(&gate);
    assert(!rc || rc==PTHREAD_BARRIER_SERIAL_THREAD);
}
static int rc;
static void *worker(void *arg) {
    for(int i=0;i<6000;i++){
        meet();
        if(i%3==0) meet();
        rc=wake(i%2, i%2 ? -1:123, 0,0);
        if(i%3==1) meet();
        meet();
    }
    return arg;
}

int main(void) {
    for(int i=0;i<2;i++) assert(!pthread_mutex_init(&session[i].mut,NULL));
    for(int h=-1;h<1;h++){
        assert(wake(-1,h,0,0)==107 && !dispatched);
        for(int closing=0;closing<2;closing++){
            session[0].state=closing?3:0;
            assert(wake(0,h,1013,0)==1013 && calls==1 && !dispatched);
            assert(wake(0,h,70,71)==71 && calls==2 && !dispatched);
            assert(wake(0,h,4,0)==(closing && !PATCHED ? 107 : 0));
            assert(calls==2 && dispatched==!closing);
            assert(wake(0,h,70,0)==(closing && !PATCHED ? 107 : 0));
            assert(calls==2 && dispatched==!closing);
            assert(wake(1,h,0,0)==0 && dispatched==1);
        }
    }
    pthread_t thread;
    assert(!pthread_barrier_init(&gate,NULL,2));
    assert(!pthread_create(&thread,NULL,worker,NULL));
    int stopped=0, delivered=0;
    for(int i=0;i<6000;i++){
        int d=i%2;
        struct handle_list *s=session+d;
        s->state=0;
        assert(!fastrpc_session_get(d) && !fastrpc_session_get(d));
        meet();
        if(i%3==1) meet();
        pthread_mutex_lock(&s->mut);
        s->state=FASTRPC_DOMAIN_STATE_DEINIT;
        pthread_mutex_unlock(&s->mut);
        if(i%3==0) meet();
        meet();
        assert(calls==1 && dispatched<=1 && s->ref==2);
        assert(rc==(!dispatched && !PATCHED ? 107:0));
        if(i%3==0) assert(!dispatched);
        if(i%3==1) assert(dispatched);
        stopped+=!dispatched; delivered+=dispatched;
        assert(fastrpc_session_get(d)==107);
        assert(fastrpc_session_put(d)==1 && fastrpc_session_put(d)==0);
    }
    assert(!pthread_join(thread,NULL));
    assert(!pthread_barrier_destroy(&gate));
    printf("%s,%d,%d,%d\n", PATCHED?"candidate":"baseline",delivered,stopped,PATCHED?0:stopped);
}
"""
with tempfile.TemporaryDirectory() as workspace:
    exe = Path(workspace) / "test"
    print("version,delivered,closed_before_get,acquisition_errors", flush=True)
    for patched in (False, True):
        refs, wake = extract(patched)
        subprocess.run(["cc", "-std=c11", "-pthread", "-O2", "-Wall", "-Werror",
                        "-Wno-unused-but-set-variable", "-DPATCHED=" + str(int(patched)),
                        "-x", "c", "-", "-o", exe], input=prefix+refs+driver+wake+suffix,
                       text=True, check=True)
        subprocess.run([exe], check=True, timeout=12)
