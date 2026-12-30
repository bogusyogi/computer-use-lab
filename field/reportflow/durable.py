"""A local conditional receiver whose process and projection may be replaced independently."""
from pathlib import Path
import sqlite3,sys,json,tempfile,os,subprocess
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'journey'))
from archive_receipt import valid

class Durable:
    def __init__(self,path):
        self.path=path
        with closing(self.open()) as c:
            c.execute('pragma journal_mode=WAL')
            c.execute('create table if not exists ledger(item text primary key, op text unique not null, visible integer not null)')
    def open(self):
        c=sqlite3.connect(self.path,timeout=10)
        c.execute('pragma synchronous=FULL')
        return c
    @property
    def log(self):
        with closing(self.open()) as c:return [r[0] for r in c.execute('select item from ledger order by rowid')]
    @property
    def visible(self):
        with closing(self.open()) as c:return {r[0] for r in c.execute('select item from ledger where visible')}
    def inspect(self,item):
        with closing(self.open()) as c:
            row=c.execute('select op from ledger where visible and item=?',(item,)).fetchone()
            return ('archived',row[0]) if row else ('open','')
    def history(self,item,operation):
        with closing(self.open()) as c:
            row=c.execute('select op,visible from ledger where item=?',(item,)).fetchone()
            recorded=bool(row and row[0]==operation)
            visible=bool(row and row[1])
            return dict(recorded=recorded,visible=visible,same_operation=visible and recorded)
    def submit(self,item,operation,cut=''):
        if item not in ('r17','r18') or not valid(operation):return False
        with closing(self.open()) as c:
            c.execute('begin immediate')
            if cut=='before':os._exit(27)
            try:c.execute('insert into ledger values(?,?,1)',(item,operation))
            except sqlite3.IntegrityError:return False
            if cut=='pending':os._exit(27)
            c.commit()
            if cut=='committed':os._exit(27)
            return True
    def restore_view(self):
        with closing(self.open()) as c,c:c.execute('update ledger set visible=0')
    def refresh(self,item,operation):
        # Valid only for this append-only fixture with a known disposable projection.
        with closing(self.open()) as c,c:
            return c.execute('update ledger set visible=1 where item=? and op=? and visible=0',(item,operation)).rowcount

def evaluate():
    from run import Run
    from playwright.sync_api import sync_playwright
    assert not any(os.environ.get(k) for k in ('CUA_QT_FIXTURE','CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS'))
    class Job(Run):
        def worker(self):
            super().worker()
            if self.case=='restore' and self.fired and len(self.trace['workers'])==2:
                r=Durable(self.folder/'receiver.db')
                self.catalogue.receiver=r
                self.trace['before_refresh']=r.history('r18',self.catalogue.expected)
                self.trace['refreshed']=r.refresh('r18',self.catalogue.expected) if self.repair else 0
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        for case in ('ordinary','lost_reply','exit_after_archive','restore'):
            for repair in (False,True):
                with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as root:
                    j=Job(b,root,case,1)
                    j.repair=repair
                    j.catalogue.receiver=Durable(j.folder/'receiver.db')
                    trace=j.run()
                    trace.update(repair=repair,history=Durable(j.folder/'receiver.db').history('r18',j.catalogue.expected))
                    data=json.dumps(trace,separators=(',',':'))
                    assert root not in data
                    print(data,flush=True)
        b.close()

if __name__=='__main__':
    if not __debug__:raise ValueError()
    evaluate()
