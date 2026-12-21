"""Instrument an isolated copy of an already configured FastRPC build."""
from pathlib import Path
import shutil
import subprocess
import os

source = Path(os.environ['RPC']).resolve().parents[1]
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip() == 'cee3789f0dad7238908acf3c6fded7d17a71ba6a'
dst = Path('local/timed-rpc')
shutil.copytree(source,dst,symlinks=True,ignore=shutil.ignore_patterns('.git'))
src = dst/'src'
for name in ('fastrpc_apps_user.c','listener_android.c'):
    assert (src/name).read_bytes()==subprocess.check_output(['git','show','HEAD:src/'+name],cwd=source)

def replace(text, before, after):
    if text.count(before)!=1:
        raise ValueError(before)
    return text.replace(before,after)

p=src/'fastrpc_apps_user.c'
s=p.read_text()
trace=r"""
#include <stdatomic.h>
#include <time.h>
#include <stdio.h>
#include <errno.h>
static _Atomic int x2_domain = -1;
static _Atomic unsigned x2_cursor;
static struct { long long ns; const char *tag; unsigned value; } x2_log[128];
void x2_event(int domain, const char *tag, unsigned value) {
    if (domain != atomic_load(&x2_domain)) return;
    int saved = errno;
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    unsigned i = atomic_fetch_add(&x2_cursor, 1);
    if (i < 128) {
        x2_log[i].ns = ts.tv_sec*1000000000LL + ts.tv_nsec;
        x2_log[i].tag = tag;
        x2_log[i].value = value;
    }
    errno = saved;
}
static void x2_dump(void) {
    atomic_store(&x2_domain, -1);
    unsigned n = atomic_load(&x2_cursor);
    for (unsigned i=0; i<n && i<128; i++)
        fprintf(stderr,"X2TRACE %lld %s %u\n",x2_log[i].ns,x2_log[i].tag,x2_log[i].value);
}
"""
s=replace(s,'int fastrpc_session_get(int domain) {',trace+'\nint fastrpc_session_get(int domain) {')
s, rest = s.split("int fastrpc_session_put(int domain)",1)
s=replace(s,'      if (hl->state == FASTRPC_DOMAIN_STATE_DEINIT) {\n        pthread_mutex_unlock(&hl->mut);\n        return AEE_ENOTINITIALIZED;',
          '      if (hl->state == FASTRPC_DOMAIN_STATE_DEINIT) {\n        x2_event(domain,"ref_deinit",107);\n        pthread_mutex_unlock(&hl->mut);\n        return AEE_ENOTINITIALIZED;')
s += "int fastrpc_session_put(int domain)" + rest
s=replace(s,'    handle = get_adsp_current_process1_handle(domain);\n    if (handle != INVALID_HANDLE) {\n      adsp_current_process1_exit(handle);',
          '''    atomic_store(&x2_domain, domain);
    x2_event(domain,"exit_begin",0);
    handle = get_adsp_current_process1_handle(domain);
    if (handle != INVALID_HANDLE) {
      adsp_current_process1_exit(handle);''')
s=replace(s,'    pthread_mutex_lock(&hlist_lookup(domain)->mut);\n    hlist_lookup(domain)->state = FASTRPC_DOMAIN_STATE_DEINIT;',
          '''    x2_event(domain,"exit_return",0);
    pthread_mutex_lock(&hlist_lookup(domain)->mut);
    hlist_lookup(domain)->state = FASTRPC_DOMAIN_STATE_DEINIT;
    x2_event(domain,"deinit",0);''')
s=replace(s,'    listener_android_domain_deinit(domain);','''    listener_android_domain_deinit(domain);
    x2_event(domain,"joined",0);
    x2_dump();''')
p.write_text(s)
p=src/'listener_android.c'
s='extern void x2_event(int, const char *, unsigned);\n'+p.read_text()
s=replace(s,'    if (nErr) {\n      if (nErr == AEE_EINTERRUPTED)', '''    x2_event(domain,"response",nErr);
    if (nErr) {
      if (nErr == AEE_EINTERRUPTED)''')
s=replace(s,'    FASTRPC_GET_REF(domain);','''    x2_event(domain,"ref_begin",0);
    FASTRPC_GET_REF(domain);
    x2_event(domain,"ref_held",0);''')
s=replace(s,'    if(!is_process_exiting(domain)) {\n      FARF(ERROR,\n          "Error 0x%x: %s response', '''    const int exiting = is_process_exiting(domain);
    x2_event(domain,"listener_exiting_check",exiting);
    if(!exiting) {
      FARF(ERROR,
          "Error 0x%x: %s response''')
s=replace(s,'  FARF(ALWAYS, "%s thread exiting', '  x2_event(domain,"listener_done",nErr);\n  FARF(ALWAYS, "%s thread exiting')
p.write_text(s)
subprocess.run(['make','-C',src,'-j2','libcdsprpc.la'],check=True)
