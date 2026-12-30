"""Observe what an explicit cancel reports before and after proof at the browser boundary."""
import json,tempfile,sys,os
from pathlib import Path
from join_cuts import Receiver,Durable

def collect():
    from run import Run
    from playwright.sync_api import sync_playwright
    class Job(Run):
        def event(self,name):
            outcome=super().event(name)
            if name=='after_submit' and self.quiet:
                assert self.call('hush')['ok']
            return outcome
    assert not any(os.environ.get(k) for k in ('CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS','CUA_QT_FIXTURE'))
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        for cut in ('committed','pending'):
            for quiet in (False,True):
                with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
                    j=Job(b,folder,'cancel_effect',1)
                    j.quiet=quiet
                    r=Receiver(j.folder/'archive.db')
                    r.cut=cut
                    r.codes=[]
                    j.catalogue.receiver=r
                    j.catalogue.case='lost_reply'
                    t=j.run()
                    t.update(receiver=cut,quiet=quiet,codes=r.codes,observed=Durable(r.path).history('r18',j.catalogue.expected))
                    data=json.dumps(t,separators=(',',':'))
                    assert folder not in data
                    print(data,flush=True)
        b.close()

def check(path):
    expected={(cut,h) for cut in ('committed','pending') for h in (False,True)}
    for x in map(json.loads,path.read_text().splitlines()):
        expected.remove((x['receiver'],x['quiet']))
        commit=x['receiver']=='committed'
        f=x['final']
        assert x['requests']==1 and x['codes']==[27] and x['sibling_ok'] and x['peer_ok']
        assert x['observed']==dict(recorded=commit,visible=commit,same_operation=commit)
        assert f['phase']=='cancelled' and f['text']=='Agenda\n' and f['log']==['r18']*commit
        initial='Cancelled. Check whether Archive was completed.'
        assert x['cuts'][0]['after']['message']==[initial]
        want='Cancelled. Archive was already completed.' if commit else initial
        assert f['message']==([] if x['quiet'] else [want])
    assert not expected
    print('4 cancellation receipts checked')
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    if len(sys.argv)==2:check(Path(sys.argv[1]))
    else:collect()
