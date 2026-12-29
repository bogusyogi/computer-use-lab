"""Scripted voice finals to the real lab queue only. The scheduler is never started."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0]=[str(ROOT/'journey'),str(HERE)]
from decode import VOICES,scripts
import service
import navigation
from listener import PageCorrection


def offline(event,args):
    if event.startswith(('socket.','urllib.','subprocess.','os.system','os.spawn','os.exec','os.fork','os.kill')):
        raise RuntimeError('inert queue only')


class Queue(service.Service):
    def start(self,*a):
        raise AssertionError('no driver')

    def hands(self,c):
        # Every queued proposal remains available for an external read.
        pass


def pair(q, label, surface):
    selected=q.call(dict(call='do',request=label,steps=[['click',1]]))
    assert selected['ok']
    urls=[f'https://{surface}.test/{n}' for n in (1,2)]
    before=dict(currentIndex=0,entries=[dict(id=100,url=f'https://{surface}.test/')])
    after=dict(currentIndex=1,entries=before['entries']+[dict(id=101,url=urls[0])])
    opts=[[url,str(i),None,'',False,'','preview'] for i,url in enumerate(urls,1)]
    proof=navigation.receipt(surface,before,after,opts,1,urls[0])
    note=dict(picked=1,of=2,at=urls[0],route=proof)
    assert navigation.valid(note)
    with closing(service.record(q.db)) as c:
        assert c.execute("UPDATE doing SET state='done',note=? WHERE id=?",
                         (json.dumps(note),selected['selection']['id'])).rowcount==1
    return selected['selection']


def read(q):
    with closing(service.record(q.db)) as c:
        assert c.execute("SELECT count(*) FROM jobs").fetchone()[0]==0
        stop=c.execute("SELECT stop_epoch FROM voice_input WHERE one=1").fetchone()[0]
        steps=[(json.loads(x[0]),x[1]) for x in c.execute("SELECT step,state FROM doing ORDER BY id")]
        return stop,steps


def observe(q,words,phase):
    if phase=='unrelated':
        prior=read(q)
        # The trusted owner check rejects the entire observation upstream.
        return {'outcome':'hold','asked':False,'new':[],'stop_delta':0,'duplicate_changed':read(q)!=prior}
    turn=PageCorrection(q,pair(q,'initial','blue'))
    tag=turn.onset()
    assert tag
    if phase=='replaced':
        pair(q,'again','blue')
    if phase=='different':
        PageCorrection(q,pair(q,'different','green'))
    if phase=='stopped':
        assert q.call(dict(call='halt',request='external',final=False))['ok']
    before,old=read(q)
    if words=='zephyr stop':
        # Diagnostic only. Existing external keyword events remain authoritative.
        response=q.call(dict(call='halt',request='recognized',final=False))
    elif not words:
        turn.abandon(tag)
        response=dict(ask=phase=='current')
    else:
        response=turn.final(tag,words)
    after,new=read(q)
    change=new[len(old):]
    assert new[:len(old)]==old and all(state=='waiting' for _,state in change)
    extra=[step for step,_ in change]
    outcome=('stop' if after==before+1 and not extra else
             'other' if extra==[['back'],['click',2]] and after==before else
             'hold' if not extra and after==before else 'unexpected')
    if words=='zephyr stop':
        q.call(dict(call='halt',request='recognized',final=False))
    else:
        turn.final(tag,words)
    duplicate=read(q)!=(after,new)
    return dict(outcome=outcome,asked=bool(response.get('ask')),new=extra,stop_delta=after-before,
                duplicate_changed=duplicate)


def simulate(words,phase):
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        return observe(Queue(str(Path(d)/'state.sqlite')), words, phase)


def norm(s):
    return ' '.join(s.lower().split())


def transcripts(row,reference):
    broad, grammar=(norm(row[k]['text']) for k in ('broad','grammar'))
    return dict(typed=norm(reference),broad=broad,grammar=grammar,
                agreement=broad if broad and broad==grammar else '')


PHASES=('current','replaced','different','stopped','unrelated')


def run(source,output):
    truth={k:t for k,_,t in scripts()}
    for v in VOICES:
        raw=list(map(json.loads,(source/(v+'.jsonl')).read_text().splitlines()))
        assert [r['id'] for r in raw]==list(truth)
        with (output/(v+'-queue.jsonl')).open('x') as rows:
            for r in raw:
                assert r['voice']==v and 'failed' not in r
                k=r['id']
                for arm,s in transcripts(r,truth[k]).items():
                    evidence=[simulate(s,p) for p in PHASES]
                    print(json.dumps(dict(id=k,arm=arm,voice=v,final=sha256(s.encode()).hexdigest(),
                                          results=evidence),separators=(',',':')),file=rows,flush=True)
        print(v,'queue receipts complete',flush=True)


if __name__=='__main__':
    sys.addaudithook(offline)
    if sys.argv[1:]==['--pilot']:
        for z in ('','the other one','zephyr stop'):
            print([simulate(z,p)['outcome'] for p in PHASES])
    else:
        run(Path(sys.argv[1]),Path(sys.argv[2]))
