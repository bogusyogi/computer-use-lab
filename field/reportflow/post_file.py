"""Exercise the closed-file adapter after its write returns, before worker completion."""
from pathlib import Path
import os,json,tempfile,fcntl
from playwright.sync_api import sync_playwright
from run import Run

class Post(Run):
    lock=None
    def event(self,name):
        if name=='after_save':
            self.trace['original']=self.note.read_text()
            case=self.case
            if case=='deleted_line':self.note.write_text('Edited\n')
            if case=='duplicate':self.note.write_text(self.trace['original']+'NW-2042\n')
            if case=='later_text':self.note.write_text(self.trace['original']+'Edited\n')
            if case=='replacement':
                p=self.folder/'new'
                p.write_text(self.trace['original'])
                p.replace(self.note)
            if case=='busy':
                self.lock=self.note.open()
                fcntl.flock(self.lock,fcntl.LOCK_EX)
            self.trace['external']=self.note.read_text()
        return super().event(name)
def main():
    assert not any(os.environ.get(k) for k in ('CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS','CUA_QT_FIXTURE'))
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        for case in ('stable','deleted_line','duplicate','later_text','replacement','busy'):
            with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
                j=Post(b,folder,case,1)
                try:t=j.run()
                finally:
                    if j.lock:j.lock.close()
                data=json.dumps(t,separators=(',',':'))
                assert folder not in data
                print(data,flush=True)
        b.close()
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    main()
