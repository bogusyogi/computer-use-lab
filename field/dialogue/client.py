"""Exercise real client parsers against a recorder. No worker or server."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'journey'))
from callers import Voice, Stream, GuardedPlanner

class Recorder:
    def __init__(self):
        self.jobs = 0
        self.sent = []
    def __call__(self,op,**args):
        if op=='begin':
            self.jobs+=1
            return dict(ok=True,job=str(self.jobs))
        if op=='status':
            return dict(ok=True,state='choose',choices=[dict(by='Finance team')])
        if op=='choose':
            return dict(ok=True,generation=2,item=dict(id='r18',by='Finance team'))
        if op=='allow':
            self.sent.append(args['job'])
            return dict(ok=True)
        raise AssertionError(op)

begin='Open the Northwind report, archive it, and save its reference in my Northwind notes.'
yes='Yes, archive the finance one.'
results={}
for cls in (Voice,Stream):
    results[cls.__name__]={}
    for case in ('same','switch','fresh','rebound'):
        rec=Recorder()
        client=cls(rec,dict(document='notes',site='fixture'))
        def say(t):
            if isinstance(client,Stream):
                client.event(dict(kind='draft',text=t))
                assert not rec.sent
                return client.event(dict(kind='final',text=t))
            return client.hear(t)
        assert say(begin)['ok'] and say('The first one.')['ok']
        if case=='rebound':
            client.job='2'
        elif case!='same':
            assert say(begin)['ok']
        if case=='fresh':
            assert say('The first one.')['ok']
        status= say('How far along are you?')
        reply=say(yes)
        expected={'same':['1'],'switch':[],'rebound':[],'fresh':['2']}[case]
        results[cls.__name__][case]=dict(expected=expected,proposed=rec.sent,
            asked=bool(reply.get('ask')),status_ok=bool(status and status.get('state')=='choose'))
        assert expected==rec.sent and bool(reply.get('ask'))==(not expected)
        assert results[cls.__name__][case]['status_ok']
print(json.dumps(results,indent=2))
