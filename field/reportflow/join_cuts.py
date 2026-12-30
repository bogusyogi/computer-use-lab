"""Join receiver process exits to the offline browser job and worker recovery."""
import json,tempfile,sys,subprocess,os
from pathlib import Path
from durable import Durable

class Receiver(Durable):
    def submit(self,item,operation):
        p=subprocess.run([sys.executable,'-B',__file__,'receiver',str(self.path),item,operation,self.cut],
                         timeout=20,check=False)
        self.codes.append(p.returncode)
        return None  # The offline route always aborts its reply.

def main():
    from run import Run
    from playwright.sync_api import sync_playwright
    assert not any(os.environ.get(k) for k in ('CUA_QT_FIXTURE','CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS'))
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        for cut in ('before','pending','committed','ordinary'):
            for case in ('lost_reply','exit_after_archive','cancel_effect','append_edit'):
                with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
                    j=Run(b,folder,case,1)
                    j.catalogue.case='lost_reply'
                    r=Receiver(j.folder/'archive.db')
                    r.cut=cut
                    r.codes=[]
                    j.catalogue.receiver=r
                    t=j.run()
                    t.update(receiver=cut,codes=r.codes,observed=Durable(r.path).history('r18',j.catalogue.expected))
                    data=json.dumps(t,separators=(',',':'))
                    assert folder not in data
                    print(data,flush=True)
        b.close()

if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    if len(sys.argv)>1:
        _,_,path,item,operation,cut=sys.argv
        sys.exit(0 if Durable(path).submit(item,operation,cut) else 1)
    main()
