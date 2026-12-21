"""Issue a bounded loopback completion, then stop the entire guarded group."""
import json, socket, subprocess, sys, time
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler
from urllib.error import URLError
client=build_opener(ProxyHandler({}))
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    port=sock.getsockname()[1]
base=f'http://127.0.0.1:{port}'
p=subprocess.Popen([sys.executable,str(Path(__file__).with_name('inference.py')),sys.argv[1],
                    '--serve','--port',str(port),'--seconds','90',*sys.argv[2:]])
try:
    for _ in range(80):
        if p.poll() is not None:raise RuntimeError('server exited')
        try:
            with client.open(base+'/health',timeout=1) as r:
                if json.load(r)['status']=='ok':break
        except (URLError,TimeoutError):pass
        time.sleep(.5)
    else:raise TimeoutError('health')
    data=json.dumps(dict(model='x2',prompt='2+2=',temperature=0,max_tokens=4)).encode()
    with client.open(Request(base+'/v1/completions',data,{'Content-Type':'application/json'}),timeout=20) as r:
        response=json.load(r)
        assert response['choices'][0]['text'] and 0<response['usage']['completion_tokens']<=4
        print(response['usage'])
finally:
    if p.poll() is None:p.terminate()
    p.wait(timeout=5)
with socket.socket() as sock:
    assert sock.connect_ex(('127.0.0.1',port))!=0
