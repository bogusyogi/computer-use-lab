"""Pause at worker after_save and collect an independent Qt observation."""
import os,json,tempfile
from jobs import Study,HERE
from playwright.sync_api import sync_playwright

class Post(Study):
    def event(self,name):
        if name=='after_save':
            assert not hasattr(self,'changed')
            self.changed=self.observe_editor('after-reply')
            self.disk=self.note.read_text()
        return super().event(name)

def main():
    assert not any(os.environ.get(k) for k in ('CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS','CUA_QT_FIXTURE'))
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        for kind in ('stable','disk','edit','close','dialog','reorder'):
            for pos in (0,1):
                case='post_'+kind
                with tempfile.TemporaryDirectory(dir=HERE,prefix='desk-') as td:
                    j=Post(b,td,case,1)
                    row=j.run_test(case,'direct',pos)
                    row.update(changed=j.changed,disk=j.disk,peer_ok=j.trace['peer_ok'])
                    line=json.dumps(row,separators=(',',':'))
                    assert td not in line
                    print(line,flush=True)
        b.close()
if __name__=='__main__':
    if not __debug__:raise ValueError()
    main()
