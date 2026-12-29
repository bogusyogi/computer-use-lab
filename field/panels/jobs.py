"""Two actual readers observe an isolated browser-to-file job."""
from contextlib import ExitStack,closing
from hashlib import sha256
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'reportflow'))
from run import Run, service, TEXT, SIBLING
from score import grade

CASES=('ordinary','meaning_changed','peer_front','lost_reply','cancel_post','cancel_save',
       'withdraw_late','exit_after_archive','exit_after_save','replace','append_edit','restore')
CLIENT=HERE/'read_client.mjs'
NODE=['node','--permission',*['--allow-fs-read='+str(p) for p in
            (CLIENT,BASE/'journey/report_reader.mjs',BASE/'journey/report_panel.mjs')],str(CLIENT)]


class Pipe:
    def __init__(self,argv):
        self.p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)

    def ask(self,value):
        p=self.p
        p.stdin.write(json.dumps(value,separators=(',',':'),allow_nan=False)+'\n')
        p.stdin.flush()
        if not select.select([p.stdout],[],[],18)[0]:raise TimeoutError('reader timeout')
        response=p.stdout.readline()
        if not response:raise RuntimeError('reader exited')
        return json.loads(response)

    def close(self):
        p=self.p
        if p.stdin and not p.stdin.closed:p.stdin.close()
        try:
            if p.wait(timeout=10):raise RuntimeError('unexpected reader failure')
        finally:
            if p.poll() is None:p.terminate();p.wait()


def describe(view):
    v=view['next_view']
    a,n=[view['goal']['effects'][k] for k in ('archive','note')]
    digest=sha256(json.dumps(view,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return [v['generation'],v['stop_epoch'],v['phase'],a['outcome'],n['outcome'],v['next'],
            a['permission'],n['permission'],digest]


class Observed(Run):
    def attach(self,clients):
        self.clients=clients
        self.host=None
        self.lifetime=0
        self.pending=None
        self.transitions=[]
        self.read_ns=[]
        return self

    def restart(self):
        self.close_host()
        self.lifetime+=1
        self.host=Pipe([sys.executable,'-B',str(HERE/'read_host.py'),str(self.q.db),self.job])

    def close_host(self):
        if self.host:self.host.close()
        self.host=None

    def read(self,query=None):
        query=query or {'call':'view','job':self.job}
        assert query=={'call':'view','job':self.job}
        result,duration=self.host.ask(query)
        self.read_ns.append(duration)
        return result

    def issue(self,stamp):
        questions=[client.ask(dict(op='start',stamp=stamp)) for client in self.clients]
        assert questions[0]==questions[1]
        return self.read(questions[0])

    def observe(self,event,reset=False,late=None):
        if not self.host:self.restart()
        if self.pending is None:
            anchor=self.read()
            self.pending=self.issue(anchor['stamp'])
            return
        old=self.pending
        origin=self.lifetime
        if reset=='restart':self.restart()
        proof=self.read()
        if late:late()
        direct=self.q.call(dict(call='view',job=self.job))
        evidence=dict(log=self.catalogue.receiver.log.copy(),visible=sorted(self.catalogue.receiver.visible),
                      count=self.note.read_text().splitlines().count('NW-2042'),
                      intact=self.peer.read_text()==SIBLING)
        anchor=proof['stamp']
        results=[]
        for i,client in enumerate(self.clients):
            result=client.ask(dict(op='deliver',old=old,check=proof,notice=anchor if i==0 else None,
                             rebind=anchor if reset else None))
            results.append(result)
        # A new query only after the delayed response. No fabricated client answer.
        reply=self.issue(anchor)
        witness=self.read()
        assert reply['frame']==witness['frame']==direct,(self.case,event)
        fresh=[client.ask(dict(op='deliver',old=reply,check=witness)) for client in self.clients]
        self.transitions.append(dict(event=event,connection=reset,
            old=[origin,old['stamp']['sequence'],*describe(old['frame'])],
            check=[self.lifetime,anchor['sequence'],*describe(proof['frame'])],
            now=[self.lifetime,witness['stamp']['sequence'],*describe(direct)],
            results=results,fresh=fresh,observed=evidence))
        self.pending=self.issue(witness['stamp'])

    def worker(self):
        if self.host is None:self.observe('start')
        super().worker()
        self.observe('worker_exit')

    def approve(self):
        self.observe('unchanged')
        super().approve()
        self.observe('approved')

    def event(self,name):
        response=super().event(name)
        if name in ('before_archive','sending_archive','after_archive','before_save','before_append','after_save',
                    'before_submit','after_submit'):
            self.observe(name)
        return response

    def follow(self):
        run=self.run()
        mark=grade(run)
        self.observe('switch_transport',reset='reconnect')
        self.observe('service_replaced',reset='restart')
        with closing(service.record(self.q.db)) as c:
            c.execute("insert into jobs(id,state,goal) values('elsewhere','working','{}')")
            self.observe('sibling_job')
            if self.case=='ordinary':
                original=c.execute('select * from archive_proof where job=?',(self.job,)).fetchone()
                assert original is not None
                def remove():c.execute('delete from archive_proof where job=?',(self.job,))
                def restore():c.execute('insert into archive_proof values(?,?)',tuple(original))
                remove()
                self.observe('proof_unavailable')
                restore()
                self.observe('proof_returned')
                self.observe('after_the_last_check',late=remove)
                restore()
                self.observe('final_restore')
        # Discard the outstanding application callback on both clients.
        for client in self.clients:
            r=client.ask(dict(op='deliver',old=self.pending,check=self.pending,rebind=self.pending['stamp']))
            assert r==[None,None,None]
        return dict(case=self.case,record=run,grade=mark,observations=self.transitions,read_ns=self.read_ns)


def main(out,cases):
    from playwright.sync_api import sync_playwright
    if not __debug__ or sys.platform!='linux':raise ValueError('Linux with assertions')
    if any(os.environ.get(k) for k in ('CUA_QT_FIXTURE','CUA_WEAK','CUA_BROWSER_SENDS','CUA_DESK')):
        raise RuntimeError('requires isolated defaults')
    out.mkdir()
    with ExitStack() as stack:
        clients=[stack.enter_context(closing(Pipe(NODE))) for _ in range(2)]
        pw=stack.enter_context(sync_playwright())
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        stack.callback(b.close)
        for case in cases:
            if case not in CASES:raise ValueError(case)
            with tempfile.TemporaryDirectory(dir=HERE) as t:
                job=Observed(b,t,case,1).attach(clients)
                try:row=job.follow()|{'chromium':b.version}
                finally:job.close_host()
                data=json.dumps(row,sort_keys=True,separators=(',',':'))
                if str(t) in data:raise ValueError('unexpected fixture path')
                with (out/(case+'.json')).open('x') as stream:print(data,file=stream)
                print(case,len(row['observations']),row['grade']['exact'],flush=True)


if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2:] or CASES)
