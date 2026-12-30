"""Two read-only clients span the manual release of a temporary file lock."""
import sys,json,tempfile
from contextlib import ExitStack
from pathlib import Path
from jobs import Pipe,NODE,HERE
from post_file import Post
from report_feed import ReportFeed
sys.path.insert(0,str(HERE.parent/'allowance'))
from validate_views import valid
from playwright.sync_api import sync_playwright

class Follow(Post):
    def worker(self):
        super().worker()
        if self.lock and not hasattr(self,'first'):
            self.feed=ReportFeed(self.q,self.job,valid)
            self.first=self.feed.read()
            self.trace['first_state']=self.state()
            self.trace['first_counts']=self.first['frame']['goal']['effects']['note']
            for client in self.clients:
                assert client.ask(dict(op='start',stamp=self.first['stamp']))==dict(call='view',job=self.job)
            if self.release:self.lock.close()
    def complete(self):
        now=self.feed.read()
        self.trace['last_counts']=now['frame']['goal']['effects']['note']
        self.trace['delayed']=[]
        self.trace['fresh']=[]
        for i,c in enumerate(self.clients):
            self.trace['delayed'].append(c.ask(dict(op='deliver',old=self.first,check=now,notice=now['stamp'] if i==0 else None)))
            c.ask(dict(op='start',stamp=now['stamp']))
            self.trace['fresh'].append(c.ask(dict(op='deliver',old=now,check=self.feed.read())))
        assert self.trace['external']==self.note.read_text()

def main():
    import os
    assert not any(os.environ.get(k) for k in ('CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS','CUA_QT_FIXTURE'))
    with sync_playwright() as pw,ExitStack() as stack:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        stack.callback(b.close)
        clients=[]
        for i in range(2):
            c=Pipe(NODE)
            stack.callback(c.close)
            clients.append(c)
        for release in (True,False):
            with tempfile.TemporaryDirectory(dir=HERE) as folder:
                j=Follow(b,folder,'busy',1)
                j.clients=clients
                j.release=release
                try:
                    row=j.run()
                    j.complete()
                finally:
                    if j.lock:j.lock.close()
                row['unlock']=release
                data=json.dumps(row,separators=(',',':'))
                assert folder not in data
                print(data,flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    main()
