"""One task, two different controllers. python3 -B handoff.py OUTPUT COHORT REPEATS
The first controller is Python and the second Node.js, or the other way round. The page's own trace counts the effects.
guarded             the host keeps the intention, so both controllers work under one authorization
no_wait             control: neither controller waits after the other one voided its view
fresh_authorization control: the second controller's host forgot, and issues a new permission for the same words
"""
import json,os,platform,random,subprocess as sp,sys,tempfile,threading,time
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'durable')]
import shards
from harness import Browser,Script,Service,TOKENS,chromium,grant,wait
from intents import Intents,read
CASES=('lost_reply','left_after_look','never_started','service_killed','both_at_once','stopped_by_second','said_twice','heard_twice')
WAIT=[True]   # False only in the no_wait control.
def node(svc,g,mode):
    p=sp.Popen(['node',str(HERE/'controller.mjs'),str(svc.path),mode],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,text=True,env=dict(os.environ,**({} if WAIT[0] else dict(CU_NO_WAIT='1'))))
    p.stdin.write(json.dumps(dict(token=TOKENS['alice'],open=g['open'],surface=g['surface'])))
    p.stdin.close()
    return p
def answer(p):
    out=p.stdout.read()
    p.wait(20)
    if not out:raise RuntimeError(p.stderr.read()[-400:])
    return json.loads(out)
def python(svc,g,mode,prefix):
    """The same behaviour from the lab's own client."""
    s=Script(svc.client(),g,prefix)
    if 'error' in (o:=s.open()):return dict(end=o['error'])
    if mode=='stop':
        r=s.stop()
        return dict(end='stopped',handed=r['handed'],in_flight=r['in_flight'])
    lost=0
    for _ in range(40):
        st=s.status()
        if st['goal']['state'] in ('verified','stopped','unverified'):return dict(end=st['goal']['state'])
        if st['reservations']:
            time.sleep(.05)
            continue
        v=s.observe()
        if mode=='observe':return dict(end='left')
        if 'error' in v:return dict(end=v['error'])
        if mode=='blind':
            s.c.send(s.action(v))
            time.sleep(.005)
            s.c.close()
            return dict(end='left_blind')
        r=s.send(s.action(v))
        if r.get('error')=='observe_first' and WAIT[0]:   # The other controller looked in between. See controller.mjs.
            lost+=1
            time.sleep(random.random()*.02*2**min(lost,5))
    return dict(end='gave_up')
def run(kind,svc,g,mode,prefix):return answer(node(svc,g,mode)) if kind=='node' else python(svc,g,mode,prefix)
def trial(folder,endpoint,host,n,case,receiver,first,arm,rep):
    second='python' if first=='node' else 'node'
    WAIT[0]=arm!='no_wait'
    item=f'item-{n:05d}'
    row=dict(id=n,case=case,receiver=receiver,first=first,variant=arm,rep=rep)
    host.reset(item,False)
    mem=Intents(Path(folder)/'intents.sqlite',{item})
    words=f'press the {item.replace("-"," ")} button'
    heard=[mem.hear('u1',words[:9],False),mem.hear('u1',words,True)]
    assert heard[1]==dict(state='granted',object=item),heard
    def task(scope,authorization):
        g=grant(item,receiver,verb='increment',task=scope)
        g['authorizations']=dict(W1=authorization)
        return g
    tasks=[task('one',mem.authorization('u1'))]
    if case=='said_twice':
        mem.hear('u2',words,True)
        tasks.append(task('two',mem.authorization('u2')))
    if case=='heard_twice':
        assert mem.hear('u1',words,True)['state']=='granted'
        tasks.append(task('two',mem.authorization('u1')))   # A second controller got the same utterance.
    if arm=='fresh_authorization':tasks=[tasks[0],task('two','another-'+item)]
    svc=Service(folder,tasks,{receiver:dict(kind=receiver,endpoint=endpoint)})
    svc.start()
    one,last=tasks[0],tasks[-1]
    want=2 if case=='said_twice' else 1
    if case in ('lost_reply','said_twice','heard_twice'):row['a']=run(first,svc,one,'blind' if case=='lost_reply' else 'full','a')
    if case=='left_after_look':row['a']=run(first,svc,one,'observe','a')
    if case=='service_killed':
        svc.arm('delivered','one')
        got=[]
        t=threading.Thread(target=lambda:got.append(run(first,svc,one,'blind','a')))
        t.start()
        svc.at('delivered','one')
        t.join()
        svc.kill()
        svc.start()
        row['a']=got[0]
    if case=='both_at_once':
        got={}
        t=threading.Thread(target=lambda:got.update(a=run(first,svc,one,'full','a')))
        t.start()
        row['b']=run(second,svc,last,'full','b')
        t.join()
        row['a']=got['a']
    elif case=='stopped_by_second':
        svc.arm('reserved','one')
        got=[]
        t=threading.Thread(target=lambda:got.append(run(first,svc,one,'full','a')))
        t.start()
        svc.at('reserved','one')
        row['b']=run(second,svc,one,'stop','b')
        svc.go('one')
        t.join()
        row['a']=got[0]
        want=0
    else:row['b']=run(second,svc,last,'full','b')
    wait(lambda:not svc.open_ops('one'),2)
    t=host.trace()
    row.update(commits=len(t['commits']),inputs=len(t['inputs']),wanted=want,phases=[r[1] for g in tasks for r in svc.rows(g['open']['scope'])])
    svc.finish()
    bad=[]
    if row['commits']>want:bad.append('duplicate' if want else 'sent_after_stop')
    if row['phases'].count('consumed')>row['commits']:bad.append('false_receipt')
    if row['b']['end']=='verified' and not row['commits']:bad.append('false_success')
    held=row['phases'].count('reserved')
    row.update(faults=bad,result='failed' if bad else 'done' if row['commits']==want else 'held' if held else 'omitted')
    return row
SPEECH=[('press the save button','press','save'),('Press save.','press','save'),('please click the item 7 button now','press','item-7'),('ok push the send button','press','send'),('click save again','press','save'),
 ("don't press the save button",'ask',None),('do not press save','ask',None),('Don’t click send','ask',None),('never press delete','ask',None),('press save, not delete','ask',None),('press save instead of delete','ask',None),
 ('press the button unless it is red','ask',None),('press save if it is ready','ask',None),('should i press save?','ask',None),('maybe press save','ask',None),('press save tomorrow','ask',None),('press save and send','ask',None),
 ('press','ask',None),('press the','ask',None),('save','ask',None),('i pressed save','ask',None),('she said press the save button','ask',None),('press save cancel that','cancel',None),('cancel','cancel',None),('stop','cancel',None),
 ('no wait','cancel',None),('never mind','cancel',None),('forget it','cancel',None),('hold on','cancel',None),('press save scratch that','cancel',None),('push it','ask',None),('hit the road','ask',None),('click no','ask',None),('press the not button','ask',None)]
# Written after the rules were final, and not used to change them.
FRESH=[('now press save','press','save'),('please push the delete button please','press','delete'),('Click the send button again.','press','send'),('hit save once more','press','save'),
 ('press save, no, send','ask',None),("i wouldn't press save",'ask',None),('press anything but save','ask',None),('press save twice','ask',None),('let me press save myself','ask',None),('leave save alone','ask',None),('press the archive button','ask',None),
 ('press save or send','ask',None),('avoid pressing save','ask',None),('go ahead and press save','ask',None),('press save actually stop','cancel',None),('ok forget that','cancel',None),('press hold on','cancel',None),('press save before lunch','ask',None),('did you press save','ask',None),('PRESS SAVE!','press','save')]
def main(out,cohort,repeats):
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-hand-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version):
        host=Browser(page)
        plan=[(c,r,f,'guarded') for c in CASES for r in ('keyed','click') for f in ('python','node')]+[(c,r,f,'fresh_authorization') for c in ('lost_reply','both_at_once') for r in ('keyed','click') for f in ('python','node')]+[('both_at_once',r,f,'no_wait') for r in ('keyed','click') for f in ('python','node')]
        for rep in range(int(repeats)):
            for c,r,f,arm in plan:
                with tempfile.TemporaryDirectory(dir=tmp,ignore_cleanup_errors=True) as d:
                    try:row=trial(d,endpoint,host,len(rows)+1,c,r,f,arm,rep)
                    except Exception as e:row=dict(id=len(rows)+1,case=c,receiver=r,first=f,variant=arm,rep=rep,result='error',faults=['error'],reason=repr(e)[:500])
                rows.append(row)
    KNOWN={'save','send','delete','item-7'}
    speech=[dict(set=name,text=t,wanted=[k,o],got=list(read(t,KNOWN))) for name,part in (('tuned',SPEECH),('fresh',FRESH)) for t,k,o in part]
    # Every prefix of every sentence, as a recognizer streams it. Only the finished one may count.
    m=Intents(':memory:',KNOWN)
    partial=[m.hear(f'p{i}',t[:n],False)['state'] for i,(t,_,_) in enumerate(SPEECH) for n in range(1,len(t))]
    data=dict(cohort=cohort,browser=version,platform=platform.platform(),node=sp.run(['node','--version'],capture_output=True,text=True).stdout.strip(),
        sources=dict(shards.sources(),**{'frontier/'+f:shards.sha(HERE/f) for f in ('handoff.py','intents.py','controller.mjs')}),speech=speech,partials=dict(Counter(partial)),rows=rows)
    Path(out).write_text(json.dumps(data))
    for k,v in sorted(Counter((r['variant'],r['case'],r['receiver'],r['result'],','.join(r['faults']),(r.get('reason') or '')[:90]) for r in rows).items()):print(*k,v)
    print('speech',dict(Counter((s['set'],s['wanted']==s['got'],s['got'][0]=='press' and s['wanted'][0]!='press') for s in speech)),[s for s in speech if s['wanted']!=s['got']],'partials',data['partials'])
if __name__=='__main__':main(*sys.argv[1:])
