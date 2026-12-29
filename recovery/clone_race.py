"""Two real NOCA Store runners on separate copies, held open together."""
import json, multiprocessing as mp, os, shutil, sys, tempfile, time, urllib.request
from pathlib import Path
from noca_agent.store import Store, StoreError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'control'))
from control import Service, MSG
from wire import Approval

TASK='copy-test'
SCOPE=dict(actor='user',account='test',chat='chat-1',verb='send')
BODY=json.dumps(MSG,separators=(',',':')).encode()


def worker(ch, directory, host, url):
    with Store(directory).runner(TASK) as token:
        ch.send('ready')
        while True:
            command=ch.recv()
            if command=='exit':break
            op,decision,epoch=command
            if op=='claim':
                grant=Approval(host,decision)
                ok=grant.claim(SCOPE,url,BODY) if epoch is None else grant.claim_current(SCOPE,url,BODY,epoch)
                ch.send(ok)
            elif op=='send':
                with urllib.request.urlopen(urllib.request.Request(url,data=BODY),timeout=5) as r:
                    ch.send(r.read()==b'sent')


def run(root):
    svc=Service()
    url=svc.url+'/send'
    host=root/'outside.db'
    live=root/'live'
    clone=root/'copy'
    Store(live,create=True).create_task(TASK,'one message','sequential')
    shutil.copytree(live,clone)
    ctx=mp.get_context('spawn')
    children=[]
    def response(ch):
        if not ch.poll(100):raise TimeoutError('runner unavailable')
        return ch.recv()
    def call(i,op,decision,epoch):
        ch=children[i][1]
        ch.send((op,decision,epoch))
        return response(ch)
    try:
        for folder in (live,clone):
            parent,child=ctx.Pipe()
            p=ctx.Process(target=worker,args=(child,folder,host,url))
            p.start()
            child.close()
            children.append((p,parent))
        for p,ch in children:assert response(ch)=='ready'
        try:
            with Store(live).runner(TASK):raise AssertionError('second owner of live directory')
        except StoreError as e:assert e.code=='runner_active'
        print(json.dumps(dict(same_store='refused',distinct_copies='both active')),flush=True)
        for mode in ('no_fence','fence','already_claimed'):
            svc.got.clear()
            grant=Approval(host,mode)
            grant.issue(SCOPE,url,MSG,time.time()+60)
            old=new=None
            if mode!='no_fence':old=grant.transfer()
            if mode=='already_claimed':
                # A send that may have started cannot safely be reassigned.
                first=call(0,'claim',mode,old)
                new=grant.transfer()
            else:
                if mode=='fence':new=grant.transfer()
                first=call(0,'claim',mode,old)
            second=call(1,'claim',mode,new)
            for i,claimed in enumerate((first,second)):
                if claimed:assert call(i,'send',mode,None)
            print(json.dumps(dict(mode=mode,old_admitted=first,new_admitted=second,
                                  received=len(svc.got))),flush=True)
            assert (first,second)==(mode!='fence',mode=='fence') and svc.got==[MSG]
    finally:
        for p,ch in children:
            if p.is_alive():
                try:ch.send('exit')
                except BrokenPipeError:pass
            p.join(8)
            if p.is_alive():p.kill();p.join()
            ch.close()
        svc.http.shutdown()
        svc.http.server_close()
    assert all(p.exitcode==0 for p,_ in children)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('run with assertions enabled')
    with tempfile.TemporaryDirectory() as d:run(Path(d))
