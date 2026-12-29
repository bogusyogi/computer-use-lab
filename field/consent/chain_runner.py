"""Known synthetic transcripts cross two callers, listener ownership, actual worker and receiver."""
from contextlib import closing
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import tempfile
from decode_items import HERE,VOICES
sys.path.insert(0,str(HERE.parent/'reportflow'))
from run import Run,service,ITEMS,URL,SIBLING,identifier,digest,EXIT
from callers import clean,YES
from listener import Listener

ARMS=('one','spoken','host')


def schedules():
    cases=[r.split('\t') for r in (HERE/'chains.tsv').read_text().splitlines()]
    assert len(cases)==len(set(c[0] for c in cases))==12
    return cases


def dialogue(path,key):
    return {z[key]:z['grammar']['text'] for z in map(json.loads,path.read_text().splitlines())}


class Starter:
    def __init__(self):
        js=HERE/'starter.mjs'
        self.p=subprocess.Popen(['node','--permission','--allow-fs-read='+str(js),str(js)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)

    def call(self,op,frame):
        self.p.stdin.write(json.dumps(dict(op=op,view=frame['next_view']))+'\n')
        self.p.stdin.flush()
        if not select.select([self.p.stdout],[],[],8)[0]:raise TimeoutError('starter')
        return json.loads(self.p.stdout.readline())

    def close(self):
        self.p.stdin.close()
        try:
            if self.p.wait(timeout=10)!=0:raise ValueError('starter failed')
        finally:
            if self.p.poll() is None:self.p.terminate();self.p.wait()


class Trial(Run):
    def user(self):
        v=self.call('view')
        choice=self.starter.call('select',v)
        assert choice==dict(job=self.job,generation=1,call='choose',which=0)
        a=Listener(self.q,self.job)
        first=a.final(a.onset(),('the first one','the second one')[choice['which']])
        assert first['ok'] and first['item']==ITEMS[0]
        handoff=self.starter.call('carry',self.call('view'))
        assert handoff==dict(job=self.job,generation=first['generation'],selection=0)
        stale=a.onset()
        b=Listener(self.q,self.job)
        assert b.voice.inherit_choice(first|dict(job=self.job))
        self.steps['old_final_ok']=a.final(stale,'yes').get('ok',False)
        # A transferred choice can be corrected, but it cannot authorize an effect.
        self.steps['carried_yes_ok']=b.final(b.onset(),'yes').get('ok',False)
        self.steps['early_grants']=self.c.execute('select count(*) from yes').fetchone()[0]
        move=b.final(b.onset(),self.correction)
        self.steps['corrected']=move.get('ok') is True and move.get('item')==ITEMS[1]
        record=self.c.execute('select * from jobs').fetchone()
        self.catalogue.expected=identifier(digest(record,ITEMS[1],str(self.note)))
        if not self.steps['corrected']:return
        turn=b.onset()
        request=self.initial
        confirm=bool(re.fullmatch(YES,clean(request)))
        if self.arm!='one' and confirm:
            # No permission is granted for the proposal itself.
            b.abandon(turn)
            self.steps['extra']=True
            turn=b.onset()
            explicit=(self.confirmation=='confirm finance now' if self.arm=='spoken' else self.host_accept)
            if not explicit:
                b.abandon(turn)
                self.steps['external_no']=True
                return
            request='yes archive the finance one'
        if self.name=='owner':
            renewed=Listener(self.q,self.job)
            self.steps['change']='owner'
        if self.name=='changed':
            assert self.call('choose','select-again',generation=3,which=0)['ok']
            self.steps['change']='selection'
        answer=b.final(turn,request)
        self.steps['answer']='ask' if answer.get('ask') else 'accepted' if answer.get('ok') else 'held'
        self.steps['replay_ok']=b.final(turn,request).get('ok',False)

    def run_chain(self,starter,data,voice,arm,heard,extra):
        self.starter=starter
        self.name,case,qid,aid,_=data
        assert case==self.case
        self.arm=arm
        self.initial=heard[qid]
        self.correction=heard['s02']
        self.confirmation=extra[aid]
        # External scripted confirmation is additional evidence from a separate input channel.
        host={k:w for k,w,text in [s.split('\t') for s in (HERE/'challenge.tsv').read_text().splitlines()]}
        self.host_accept=host[aid]=='yes'
        self.steps=dict(voice=voice,name=self.name,arm=arm,change=None,extra=False,external_no=False,
                        first=qid,reply=aid,initial=self.initial,correction=self.correction,check=self.confirmation)
        try:
            goal=dict(site=URL,report='Northwind',document=str(self.note))
            key='-'.join((self.name,arm,voice))
            self.job=self.q.call(dict(call='begin',request=key,goal=goal))['job']
            self.worker()
            self.user()
            self.steps['state_before']=self.call('status')['state']
            self.steps['granted']=self.c.execute("select count(*) from yes where state='given'").fetchone()[0]
            if self.steps['state_before']=='ready':
                self.worker()
                if self.trace['workers'][-1]==EXIT:self.worker()
            self.trace.update(final=self.state(),sibling_ok=self.peer.read_text()==SIBLING,
                history=self.catalogue.receiver.history('r18',self.catalogue.expected),
                grants=[r[0] for r in self.c.execute('select state from yes')],
                receipt_ok=[x[0]==self.catalogue.expected for x in self.c.execute('select operation from archive_proof')])
        finally:
            self.c.close()
            self.catalogue.close()
        return dict(decision=self.steps,trace=self.trace)


def run(out,voices,arms=ARMS,plans=None):
    from playwright.sync_api import sync_playwright
    if sys.platform!='linux' or not __debug__:raise RuntimeError('Linux with assertions')
    if any(os.environ.get(k) for k in ('CUA_QT_FIXTURE','CUA_WEAK','CUA_BROWSER_SENDS','CUA_DESK')):
        raise RuntimeError('requires default offline providers')
    out.mkdir()
    with closing(Starter()) as starter,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            for voice in voices:
                assert voice in VOICES
                heard=dialogue(HERE/'heard'/(voice+'.jsonl'),'key')
                extra=dialogue(HERE/'extra'/(voice+'.jsonl'),'id')
                for arm in arms:
                    with (out/(voice+'-'+arm+'.jsonl')).open('x') as f:
                        for data in (schedules() if plans is None else plans):
                            with tempfile.TemporaryDirectory(dir=HERE) as t:
                                m=Trial(browser,t,data[1],1)
                                r=m.run_chain(starter,data,voice,arm,heard,extra)
                                r.update(chromium=browser.version)
                                z=json.dumps(r,sort_keys=True,separators=(',',':'))
                                assert str(t) not in z
                                print(z,file=f,flush=True)
                            print(voice,arm,data[0],r['trace']['final']['phase'],flush=True)
        finally:browser.close()


if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2:] or VOICES)
