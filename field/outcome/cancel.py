"""Real job state machine on temporary SQLite. All adapters and scheduler are inert."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'journey'))
import adapters
import service
from callers import GuardedPlanner,Planner

ITEMS=[dict(id='r17',name='Report',by='Sales team',ref='A'),
       dict(id='r18',name='Report',by='Finance team',ref='B')]

def offline(event,args):
    if event.startswith(('socket.','urllib.','subprocess.','os.kill')):
        raise AssertionError('inert fixture only')


class Manual(service.Service):
    def start(self,*args):
        assert args[0]=='worker'


class Scenario:
    def __init__(self,db,when,words):
        self.svc=Manual(db)
        self.seq=0
        self.when=when
        self.words=words
        self.caller=GuardedPlanner(self.call,dict(site='fixture',document='notes'))
        self.ack=None
        self.archives=[]
        self.notes=[]

    def call(self,op,**args):
        self.seq+=1
        return self.svc.call(dict(call=op,request=str(self.seq),**args))

    def hook(self,stage):
        if self.when==stage:
            assert self.ack is None
            self.ack=self.caller.final(self.words)

    def find(self,name):
        return ITEMS
    def bind_archive(self,operation):
        self.operation=operation
    def open(self,item):
        return item["id"] not in self.archives
    def archive(self,item,notify):
        notify()
        self.archives.append(item['id'])
        self.confirmed=self.operation
        return 'delivered',''
    def archived(self,item):
        return item['id'] in self.archives and self.operation==self.confirmed
    def close(self):
        pass
    def add(self,ref):
        self.hook('inside_save')
        if ref not in self.notes:
            self.notes.append(ref)
        return ''

    def worker(self):
        worker=service.Worker(self.svc.db,self.caller.job)
        assert not worker.weak
        worker.hook=self.hook
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                worker.run()
        finally:
            worker.c.close()

    def execute(self):
        job=self.call('begin',goal=dict(site='fixture',document='notes',report='report'))['job']
        self.caller.job=job
        self.worker()
        if self.when!='found':
            assert self.caller.make('choose',dict(which='first'))['ok']
            assert self.caller.final('No, the other one.')['item']==ITEMS[1]
            assert self.caller.final('Yes, archive the finance one.')['ok']
            self.worker()
        self.hook('late')
        status=self.call('status',job=job)
        assert set(self.archives)<=set(['r18']) and len(self.archives)<=1 and self.notes in ([],['B'])
        return dict(archives=len(self.archives),notes=len(self.notes),
                    acknowledged=self.ack and self.ack.get('ok'),
                    at_cancel={k:e['state'] for k,e in (self.ack or {}).get('steps',{}).items()},
                    end=status['state'],after={k:e['state'] for k,e in status['steps'].items()},
                    narrating=[e['text'] for e in status['speech'] if e['state']=='playing'])


def run(cls,stage,words='Forget the whole thing.'):
    with tempfile.TemporaryDirectory(dir=ROOT/'field/outcome') as tmp:
        fixture=cls(str(Path(tmp)/'jobs.sqlite'),stage,words)
        with patch.object(adapters,'Site',lambda url:fixture),patch.object(adapters,'document',lambda path,base:fixture),\
             patch.object(service,'seen',lambda path:'fixture'),patch.object(service,'alive',lambda pid:pid>0),\
             patch.object(Planner,'final',side_effect=AssertionError('no model')):
            return fixture.execute()


STAGES=('none','found','before_archive','sending_archive','pressing','after_archive','before_save','inside_save','after_save','late')

if __name__=='__main__':
    sys.addaudithook(offline)
    stages=('none','before_save','after_save') if '--smoke' in sys.argv else STAGES
    print(json.dumps({s:run(Scenario,s) for s in stages},indent=2))
