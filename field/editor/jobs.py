import sys,os,json,subprocess,tempfile,fcntl
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'reportflow'))
from run import Run,Child,URL,EXIT
from adapter import ReviewDocument
class Editor(Child):
    def open_document(self,path,base):return ReviewDocument(self.id,path,base)
class Study(Run):
    worker_type=Editor
    def run_test(self,case,route,pos):
        self.job=self.q.call(dict(call='begin',request='report',goal=dict(site=URL,report='Northwind',document=str(self.note))))['job']
        proc=subprocess.Popen(['/usr/bin/python3','-B',str(HERE/'widget.py'),self.job,case,route,str(pos)],
          env=dict(PATH='/usr/bin:/bin',HOME=str(self.folder),QT_QPA_PLATFORM='offscreen',XDG_RUNTIME_DIR=str(self.folder),LANG='C.UTF-8'),
          cwd=self.folder,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def read(cmd):
            if cmd:print(cmd,file=proc.stdin,flush=True)
            return json.loads(proc.stdout.readline())
        lock=None
        try:
            self.observe_editor=read
            initial=read(None)
            self.worker()
            self.approve()
            if case=='locked':
                lock=self.note.open('r')
                fcntl.flock(lock,fcntl.LOCK_EX)
            if case=='replaced':
                new=self.folder/'new'
                new.write_text('Replacement\n')
                new.replace(self.note)
            self.worker()
            stages=[]
            for i in range(3):
                if i:
                    if i==2 and case in ('review_closed','lost_cleared'):read('close-review')
                    if self.state()['phase']=='stopped':self.call('resume','again'+str(i))
                    if self.state()['phase']=='ready':self.worker()
                stages.append([self.state(),read('read')])
            return dict(case=case,route=route,pos=pos,initial=initial,stages=stages,
                peer=self.peer.read_text(),approved=len(self.trace['accepted']),workers=self.trace['workers'],
                requests=self.trace['requests'],proof=[r[0]==self.catalogue.expected for r in self.c.execute('select operation from archive_proof')])
        finally:
            if lock:lock.close()
            proc.stdin.close()
            proc.wait(timeout=5)
            self.c.close()
            self.catalogue.close()
if __name__=='__main__':
    from playwright.sync_api import sync_playwright
    assert __debug__ and not any(os.environ.get(k) for k in ('CUA_DESK','CUA_WEAK','CUA_BROWSER_SENDS','CUA_QT_FIXTURE'))
    dest=Path(sys.argv[1])
    dest.mkdir()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        for pos in range(2):
            for route in ('direct','restore','compare'):
                for i,line in enumerate((HERE/'cases.tsv').read_text().splitlines()):
                    case=line.split('\t')[0]
                    with tempfile.TemporaryDirectory(prefix='desk-',dir=HERE) as td:
                        result=Study(browser,td,case,1).run_test(case,route,pos)
                        assert td not in json.dumps(result)
                    with (dest/f'{route}{pos}-{i//12}.jsonl').open('a') as f:print(json.dumps(result,separators=(',',':')),file=f)
                    print(pos,route,case,result['stages'][-1][0]['phase'],flush=True)
        browser.close()
