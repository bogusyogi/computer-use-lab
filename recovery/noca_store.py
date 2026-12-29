"""Cold state-directory recovery experiment. Linux. No model endpoint or VM required."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
from budget import RequestBudget
import sys
import tempfile
import urllib.request
from noca_agent.store import Store, StoreError

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'control'))
from control import Service, MSG
from wire import Approval

SCOPE=dict(actor='user',account='test',chat='chat-1',verb='send')
BODY=json.dumps(MSG,separators=(',',':')).encode()
TASK='archive-report'


def trial(root,mode):
    svc=Service()
    try:
        live=root/'live'
        image=root/'image'
        url=svc.url+'/send'
        def grant(target):
            host=root if mode in ('external','both') else target
            return Approval(host/'effect.sqlite','one')
        def send(target):
            if not grant(target).claim(SCOPE,url,BODY):
                return False
            with urllib.request.urlopen(urllib.request.Request(url,data=BODY),timeout=5) as r:
                assert r.read()==b'sent'
            # No local acknowledgement. The receiver can see it, the worker cannot prove it.
            return True
        state=Store(live,create=True)
        state.create_task(TASK,'fixture send','sequential')
        import time
        grant(live).issue(SCOPE,url,MSG,time.time()+120)
        shutil.copytree(live,image)
        budget=RequestBudget(root/'host.sqlite',TASK)
        budget.create(1)
        result=subprocess.run([sys.executable,'-B',__file__,'child',str(root),url,mode],timeout=90)
        assert result.returncode==-signal.SIGKILL and svc.got==[MSG]
        assert Store(live).read_task(TASK)['used_requests']==1
        # Reopen either the actual crashed store or the cold pre-send image.
        target=live if mode=='crash' else image
        restored=Store(target)
        before=restored.read_task(TASK)['used_requests']
        with restored.runner(TASK,recover=True) as token:
            events=restored.events(TASK)
            audit=any(e['kind']=='audit' and e['data']=={'intent':'one'} for e in events)
            interrupted=any(e['kind']=='interrupted' and e['data'].get('unfinished_outcomes')=='unknown' for e in events)
            # Reopening the same task cannot top up the external counter.
            budget.create(1)
            permitted=mode!='both' or budget.reserve()
            try:
                if permitted:restored.reserve_model_request(TASK,token,1)
                charged=permitted
            except StoreError as err:
                if err.code!='model_request_budget_exhausted':raise
                charged=False
            # An explicit lab replay probe. Stock NOCA never decides to resend in this test.
            replay=send(target)
        row=dict(mode=mode,remembered_requests=before,second_reservation=charged,
                 audit_present=audit,reported_unknown=interrupted,
                 replay_admitted=replay,received=len(svc.got))
        print(json.dumps(row),flush=True)
        assert before==int(mode=='crash') and charged==(mode in ('inside','external'))
        assert audit==interrupted==(mode=='crash')
        assert replay==(mode=='inside') and svc.got==[MSG]*(1+int(replay))
    finally:
        svc.http.shutdown()
        svc.http.server_close()


def crash_worker(root,url,mode):
    live=root/'live'
    host=root if mode in ('external','both') else live
    store=Store(live)
    with store.runner(TASK) as token:
        if mode=='both':
            assert RequestBudget(root/'host.sqlite',TASK).reserve()
        store.reserve_model_request(TASK,token,1)
        store.record_audit(TASK,token,{'intent':'one'})
        assert Approval(host/'effect.sqlite','one').claim(SCOPE,url,BODY)
        with urllib.request.urlopen(urllib.request.Request(url,data=BODY),timeout=5) as r:
            assert r.read()==b'sent'
        os.kill(os.getpid(),signal.SIGKILL)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('run with assertions enabled')
    if len(sys.argv)>1:
        crash_worker(Path(sys.argv[2]),sys.argv[3],sys.argv[4])
    else:
        for mode in ('crash','inside','external','both'):
            with tempfile.TemporaryDirectory() as d:
                trial(Path(d),mode)
