"""One synthetic report job per context, a fresh worker per run or recovery."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier
from time import time, sleep
import argparse
import json
import multiprocessing as mp
import os
import sys
import tempfile

from fixture import Catalogue, URL, ITEMS
import service
from archive_receipt import identifier
from dispatch import digest

HERE=Path(__file__).resolve().parent
TEXT='Agenda\n'
SIBLING='Earlier agenda\n'
EXIT=27
CUTS={k:'exit' for k in ('before_archive','sending_archive','after_archive','before_save','before_append','after_save')}
DURING={
    'cancel_before':('before_archive','cancel'),
    'cancel_press':('pressing','cancel'),
    'cancel_post':('before_submit','cancel'),
    'cancel_effect':('after_submit','cancel'),
    'cancel_save':('before_save','cancel'),
    'cancel_append':('before_append','cancel'),
    'withdraw_press':('pressing','take_back'),
    'withdraw_late':('after_submit','take_back'),
    'expiry_press':('pressing','expire'),
    'append_edit':('before_save','edit'),
    'replace':('before_save','replace'),
    'restore':('after_archive','restore'),
    **{'exit_'+event:(event,op) for event,op in CUTS.items()}
}
CASES=('ordinary','peer_front','lost_reply','meaning_changed',*DURING)
HOOKS={'found','pressing','before_submit','after_submit','released_archive','released_note',*CUTS}


def put(wire,value):
    wire.send_bytes(json.dumps(value,separators=(',',':'),allow_nan=False).encode())


def get(wire):
    return json.loads(wire.recv_bytes(8192))


class Bridge:
    def __init__(self,wire,url):
        self.wire=wire
        self.release=None
        self.ask('enter',url)

    def bind_release(self,fn):
        self.release=fn
        self.ask('host_gate',None)

    def ask(self,op,arg):
        put(self.wire,[op,arg])
        while True:
            response=get(self.wire)
            if type(response) is dict and set(response)=={'release'}:
                if op!='archive' or not self.release:raise RuntimeError('unexpected gate request')
                put(self.wire,self.release(response['release']))
            else:return response

    def find(self,text):return self.ask('find',text)
    def bind_archive(self,operation):return self.ask('bind',operation)
    def open(self,item):return self.ask('open',item)
    def archive(self,item,between):return tuple(self.ask('archive',item))
    def archived(self,item):return self.ask('archived',item)
    def close(self):self.ask('leave',None)


class Child(service.Worker):
    def open_site(self,url):return Bridge(self.wire,url)

    def hook(self,name):
        put(self.wire,['point',name])
        if get(self.wire)=='exit':os._exit(EXIT)


def work(db,job,wire,worker_type=Child):
    child=worker_type(db,job)
    child.wire=wire
    try:child.run()
    finally:
        child.c.close()
        wire.close()


class Manual(service.Service):
    """The parent is the only scheduler. The service still serializes each request on disk."""
    def wake(self,c,job):pass
    def start(self,*args):raise RuntimeError('no other processes')


class Run:
    worker_type=Child

    def __init__(self,browser,folder,case,repeat):
        self.case=case
        self.fired=False
        self.trace=dict(case=case,repeat=repeat,events=[],workers=[],cuts=[],timeline=[])
        self.folder=Path(folder)
        self.note=self.folder/'notes'
        self.peer=self.folder/'sibling'
        self.note.write_text(TEXT)
        self.peer.write_text(SIBLING)
        self.q=Manual(str(self.folder/'jobs.db'))
        self.catalogue=Catalogue(browser,self.trace,self.event)
        self.c=service.record(self.q.db)

    def call(self,op,key=None,**params):
        return self.q.call(dict(call=op,request=key or op,job=self.job,**params))

    def state(self):
        row=self.call('status')
        speech=[s['text'].replace(str(self.note),'<note>') for s in row['speech'] if s['state']=='playing']
        return dict(phase=row['state'],message=speech,why=row['why'],
                    steps={k:v['state'] for k,v in row['steps'].items()},
                    satisfied=row['goal']['satisfied'],open=row['goal']['open'],
                    uncertain=row['goal']['uncertain'],log=self.catalogue.receiver.log.copy(),
                    visible=sorted(self.catalogue.receiver.visible),text=self.note.read_text())

    def event(self,name):
        if name not in HOOKS:raise ValueError(name)
        self.trace['events'].append(name)
        when,op=DURING.get(self.case,(None,None))
        if name!=when or self.fired:return
        self.fired=True
        cut=dict(at=name,op=op,before=self.state())
        if op in ('cancel','take_back'):
            answer=self.call(op)
            cut['accepted']=answer['ok']
            cut['reason']=answer.get('why','')
        elif op=='edit':
            with self.note.open('a') as out:out.write('Meeting moved\n')
        elif op=='replace':
            new=self.folder/'replacement'
            new.write_text('Other meeting\n')
            os.replace(new,self.note)
        elif op=='expire':
            remaining=self.until-time()
            cut['unexpired_before']=remaining>0
            if remaining>0:sleep(remaining+0.015)
            cut['expired_after']=time()>=self.until
        elif op=='restore':
            self.catalogue.receiver.restore_view()
        elif op!='exit':raise ValueError(op)
        cut['after']=self.state()
        self.trace['cuts'].append(cut)
        if op in ('restore','exit'):return 'exit'

    def worker(self):
        ctx=mp.get_context('spawn')
        parent,child=ctx.Pipe()
        p=ctx.Process(target=work,args=(self.q.db,self.job,child,self.worker_type))
        p.start()
        child.close()
        try:
            while parent.poll(22):
                try:op,arg=get(parent)
                except EOFError:break
                if op=='host_gate' and arg is None:
                    def release(consume):
                        put(parent,{'release':consume})
                        if not parent.poll(12):raise RuntimeError('release unavailable')
                        return get(parent) is True
                    self.catalogue.site.bind_release(release)
                    put(parent,None)
                else:
                    put(parent,self.event(arg) if op=='point' else self.catalogue.ask(op,arg))
            p.join(4)
            if p.exitcode not in (0,EXIT):raise RuntimeError(('worker failed',p.exitcode))
            self.trace['workers'].append(p.exitcode)
        finally:
            parent.close()
            if p.is_alive():
                p.terminate()
                p.join()
            self.catalogue.leave()
        self.trace['timeline'].append(self.state())

    def approval_seconds(self):return 2.5 if self.case=='expiry_press' else 60

    def approve(self):
        first=self.call('choose','one',which=0,generation=1)
        assert first['ok'] and first['item']==ITEMS[0]
        current=self.call('choose','two',which='other',generation=2)
        assert current['ok'] and current['item']==ITEMS[1]
        self.trace['obsolete']=self.call('allow','old',generation=2,item='r17')['ok']
        self.catalogue.expected=identifier(digest(self.c.execute('select * from jobs').fetchone(),ITEMS[1],str(self.note)))
        def request(i):
            return self.call('allow',f'allow-{i}',generation=3,item='r18',
                             seconds=self.approval_seconds())
        launch=Barrier(4)
        def race(i):
            launch.wait(10)
            return request(i)
        with ThreadPoolExecutor(max_workers=4) as pool:
            responses=list(pool.map(race,range(4)))
        accepted=[i for i,a in enumerate(responses) if a['ok']]
        self.trace.update(accepted=accepted,replayed=len(accepted)==1 and request(accepted[0])==responses[accepted[0]])
        rows=self.c.execute('select state,until from yes').fetchall()
        self.trace['grants']=[r[0] for r in rows]
        if len(rows)!=1:raise ValueError('unexpected approval cardinality')
        self.until=rows[0][1]

    def run(self):
        try:
            goal=dict(site=URL,report='Northwind',document=str(self.note))
            self.job=self.q.call(dict(call='begin',request='report',goal=goal))['job']
            self.worker()
            self.approve()
            self.worker()
            if self.trace['workers'][-1]==EXIT:self.worker()
            if self.state()['phase']=='stopped':
                self.call('resume')
                if self.state()['phase']=='ready':self.worker()
            self.trace.update(final=self.state(),sibling_ok=self.peer.read_text()==SIBLING,
                              permits=dict(self.c.execute('select name,state from report_release')),
                              original_response=self.call('status')['pick']==1,
                              grant_end=[r[0] for r in self.c.execute('select state from yes')],
                              receipt_ok=[x[0]==self.catalogue.expected for x in self.c.execute('select operation from archive_proof')])
        finally:
            self.c.close()
            self.catalogue.close()
        return self.trace


def main():
    from playwright.sync_api import sync_playwright
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--case',action='append',choices=CASES)
    parser.add_argument('--repeats',type=int,default=2)
    args=parser.parse_args()
    if sys.platform!='linux' or not __debug__:raise RuntimeError('use standard Linux Python')
    if any(os.environ.get(k) for k in ('CUA_QT_FIXTURE','CUA_WEAK','CUA_BROWSER_SENDS','CUA_DESK')):
        raise RuntimeError('requires default, offline lab providers')
    with args.out.open('x') as out,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            for repeat in range(1,args.repeats+1):
                for case in args.case or CASES:
                    with tempfile.TemporaryDirectory(dir=HERE,prefix='owned-') as folder:
                        row=Run(browser,folder,case,repeat).run()
                    row.update(chromium=browser.version)
                    print(json.dumps(row,sort_keys=True,separators=(',',':')),file=out,flush=True)
                    print(repeat,case,row['final']['phase'],row['final']['steps'],flush=True)
        finally:browser.close()


if __name__=='__main__':main()
