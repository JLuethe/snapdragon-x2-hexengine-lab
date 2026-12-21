"""Compile the candidate's actual acquisition functions with a two-domain fixture."""
from pathlib import Path
import subprocess
import tempfile
import sys

source=Path(sys.argv[1])/'src'
user=(source/'fastrpc_apps_user.c').read_text()
listener=(source/'listener_android.c').read_text()
body=user[user.index('bool fastrpc_listener_shutdown(int domain) {'):]
body=body[:body.index('int fastrpc_session_put(int domain) {')]
wake=next(x for x in listener.splitlines() if 'if (fastrpc_listener_shutdown(domain))' in x)
test=r'''
#define _XOPEN_SOURCE 700
#include <stdbool.h>
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
enum { AEE_SUCCESS=0, AEE_ENOTINITIALIZED=11, FASTRPC_DOMAIN_STATE_DEINIT=3 };
struct handle_list { pthread_mutex_t mut; bool listener_shutdown; int state,ref; };
static struct handle_list sessions[2];
static struct handle_list *hlist_lookup(int d){return d>=0 && d<2 ? sessions+d : NULL;}
static void set_thread_context(int d){assert(d>=0);}
#define FARF(level,fmt,name,domain,state,ref) ((void)(ref))
int fastrpc_listener_get(int,bool *);
''' + body + '''
int badstate(int domain){
    int nErr=77;
''' + wake + '''
    return nErr;
}
static pthread_barrier_t rendezvous;
static void meet(void){
    int rc=pthread_barrier_wait(&rendezvous);
    assert(!rc || rc==PTHREAD_BARRIER_SERIAL_THREAD);
}
static void *listener_thread(void *unused){
    (void)unused;
    for(int i=0;i<2000;i++){
        int d=i%2;
        bool stop=false;
        meet();
        assert(!fastrpc_listener_get(d,&stop) && !stop);
        assert(!fastrpc_session_get(1-d));
        meet();
        meet();
        assert(!badstate(d) && badstate(1-d)==77);
        assert(!fastrpc_listener_get(d,&stop) && stop);
        assert(fastrpc_session_get(d)==11);
        meet();
    }
    return NULL;
}
int main(void) {
    for(int i=0;i<2;i++) assert(!pthread_mutex_init(&sessions[i].mut,NULL));
    bool stop=true;
    assert(fastrpc_listener_get(-1,&stop)==11 && !stop);
    assert(badstate(-1)==77);
    for(int i=0;i<10000;i++){
        struct handle_list *s=&sessions[i%2];
        int d=i%2;
        s->listener_shutdown=false;
        s->state=0;
        assert(badstate(d)==77);
        assert(!fastrpc_session_get(d));
        assert(!fastrpc_listener_get(d,&stop) && !stop && s->ref==2);
        s->ref-=2;
        s->state=3;
        assert(fastrpc_listener_get(d,&stop)==11 && !stop);
        s->state=0;
        s->listener_shutdown=true;
        assert(!badstate(d) && badstate(1-d)==77);
        assert(!fastrpc_listener_get(d,&stop) && !stop && s->ref==1);
        s->ref--;
        s->state=3;
        assert(!fastrpc_listener_get(d,&stop) && stop && !s->ref);
        assert(fastrpc_session_get(d)==11 && !s->ref);
        s->listener_shutdown=false;
    }
    puts("10000 controlled cycles passed");
    pthread_t thread;
    assert(!pthread_barrier_init(&rendezvous,NULL,2));
    assert(!pthread_create(&thread,NULL,listener_thread,NULL));
    for(int i=0;i<2000;i++){
        struct handle_list *s=&sessions[i%2], *peer=&sessions[1-i%2];
        s->state=peer->state=0;
        s->listener_shutdown=peer->listener_shutdown=false;
        assert(!s->ref && !peer->ref);
        meet();
        meet();
        pthread_mutex_lock(&s->mut);
        assert(s->ref==1 && peer->ref==1);
        s->listener_shutdown=true;
        s->state=FASTRPC_DOMAIN_STATE_DEINIT;
        pthread_mutex_unlock(&s->mut);
        meet();
        meet();
        assert(s->ref==1 && peer->ref==1);
        s->ref=peer->ref=0;
    }
    assert(!pthread_join(thread,NULL));
    assert(!pthread_barrier_destroy(&rendezvous));
    puts("2000 threaded teardown cycles passed");
}
'''
with tempfile.TemporaryDirectory() as folder:
    exe=Path(folder)/'fixture'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-pthread','-x','c','-','-o',exe],
                   input=test,text=True,check=True)
    subprocess.run([exe],check=True)
