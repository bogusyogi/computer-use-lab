"""Observe live Qt drafts when the upstream archive reply is missing."""
import os,json,tempfile
from jobs import Study,HERE
from join_cuts import Receiver,Durable
from playwright.sync_api import sync_playwright

def main():
    assert not any(os.environ.get(k) for k in ('CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS','CUA_QT_FIXTURE'))
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        for pos in range(2):
            for case in ('reorder','exit_after_save','dialog_file','lost_success','cancel_save'):
                with tempfile.TemporaryDirectory(prefix='desk-',dir=HERE) as td:
                    j=Study(b,td,case,1)
                    r=Receiver(j.folder/'receiver.db')
                    r.cut='committed'
                    r.codes=[]
                    j.catalogue.receiver=r
                    j.catalogue.case='lost_reply'
                    row=j.run_test(case,'direct',pos)
                    row.update(codes=r.codes,peer_ok=j.trace['peer_ok'],paired=j.trace['paired'],
                               observed=Durable(r.path).history('r18',j.catalogue.expected))
                    data=json.dumps(row,separators=(',',':'))
                    assert td not in data
                    print(data,flush=True)
        b.close()
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    main()
