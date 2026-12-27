"""Guards that the kill matrix does not reach. Where one guard decides a scenario, a second arm runs without it.

python3 -B scenarios.py OUTPUT REPEATS [SHARD SHARDS]
result is held when every check passes and oracle.py finds no fault, otherwise failed.
"""
import itertools,json,platform,socket,sys,tempfile,time
from pathlib import Path
import attention
from harness import Service,Script,Browser,Client,TOKENS,chromium,grant,wait
from oracle import judge
def quiet(svc,*tasks,limit=2):return wait(lambda:not any(svc.open_ops(t) for t in tasks),limit)
def told(svc):
    """What the operator sees once the restarted device has looked at each held operation."""
    wait(lambda:not any(n['basis']=='not_checked' for n in attention.held(svc.store)),10)
    return attention.held(svc.store)
def begin(svc,g,place,who='alice'):
    """Open, look, and stall one act at the named point."""
    one=Script(svc.client(who),g,'a')
    one.open()
    act=one.action(one.observe())
    svc.arm(place,g['open']['scope'])
    one.c.send(act)
    svc.at(place,g['open']['scope'])
    return one,act
def stop_stalled(host,make,t,receiver,crash):
    """The browser is frozen with SIGSTOP while the driver call is open."""
    g=grant(t,receiver)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    one,act=begin(svc,g,'reserved')
    host.freeze()
    c={}
    try:
        svc.go(t)
        time.sleep(.3)
        two=Script(svc.client(),g,'s')
        t0=time.monotonic()
        two.open()
        phase=two.status(act['request_id'])['phase']
        s=two.stop()
        ms=[round(1000*(time.monotonic()-t0))]
        c.update(live_stop_answered=ms[0]<1000,live_stop_names_operation=len(s['in_flight'])==1 and s['release']=='pending',status_dispatching=phase=='dispatching')
        if crash:
            svc.kill()
            svc.start()
            two=Script(svc.client(),g,'r')
            t0=time.monotonic()
            two.open()
            s=two.stop()
            ms.append(round(1000*(time.monotonic()-t0)))
            c.update(restart_stop_answered=ms[1]<1000,stop_survived=two.attempt().get('error')=='stopped',still_reserved=len(svc.open_ops(t))==1)
        else:c['reply_not_confirmed']='error' in one.c.read()
    finally:host.thaw()
    quiet(svc,t)
    host.drain()
    final=host.trace()
    # A keyed submit is one message and had left before the stop. The click driver was still reading, so it may not send at all.
    return svc,dict(checks=c,ms=ms,final=final,rows=svc.rows(t),attention=attention.held(svc.store),**judge(t,final,svc.rows(t),int(receiver=='keyed')))
def stop_before_send(host,make,t,receiver):
    """The stop arrives after the reservation and before the driver call."""
    g=grant(t,receiver)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    one,act=begin(svc,g,'reserved')
    two=Script(svc.client(),g,'s')
    two.open()
    s=two.stop()
    svc.go(t)
    c=dict(stop_names_operation=len(s['in_flight'])==1,reply_says_not_sent=one.c.read().get('error')=='not_sent')
    final=host.trace()
    rows=svc.rows(t)
    c['released_with_proof']=[r[1:3] for r in rows]==[['released','stopped_before_send']]
    return svc,dict(checks=c,final=final,rows=rows,**judge(t,final,rows,0))
def click_wait(what,cover):
    """The button is not ready when the driver wants to click. While it waits, a stop arrives or the target changes."""
    def case(host,make,t,receiver):
        g=grant(t,receiver)
        svc=make([g])
        host.reset(t,False)
        svc.start()
        one=Script(svc.client(),g,'a')
        one.open()
        act=one.action(one.observe())
        host.page.evaluate('''k=>{if(k==='disabled')document.getElementById('control').disabled=true;else{const d=document.createElement('div');d.id='cover';
            d.style.cssText='position:fixed;inset:0;z-index:9';document.body.appendChild(d)}}''',cover)
        one.c.send(act)
        time.sleep(.8)   # The driver has checked the target and is waiting for the button.
        c=dict(waiting=not host.trace()['inputs'])
        if what=='stop':
            two=Script(svc.client(),g,'s')
            two.open()
            c['stop_names_operation']=len(two.stop()['in_flight'])==1
        else:host.page.evaluate("()=>{reset('other-0001','doc19',false)}")
        host.page.evaluate("()=>{document.getElementById('control').disabled=false;document.getElementById('cover')?.remove()}")
        r=one.c.read()
        final=host.trace()
        rows=svc.rows(t)
        c.update(refused=r.get('error')==('not_sent' if what=='stop' else 'receiver_refused'),no_input=not final['inputs'],no_effect=not final['commits'])
        return svc,dict(checks=c,final=final,rows=rows,**judge(t,final,rows,0 if what=='stop' else None))
    case.__name__=f'click_wait_{what}_{cover}'
    return case
def foreign(host,make,t,receiver):
    g=grant(t,receiver)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    one=Script(svc.client(),g,'a')
    one.open()
    act=one.action(one.observe())
    m=Script(svc.client('mallory'),g,'m')
    c=dict(open_refused=m.open().get('error')=='scope')
    m.session=one.session   # A leaked session identifier must not be enough.
    m.verb=one.verb
    c.update(act_refused=m.send(act).get('error')=='scope',status_refused=m.status().get('error')=='scope',stop_refused=m.stop().get('error')=='scope',
             nothing_sent=not host.trace()['inputs'],owner_unaffected='receipt' in one.send(act))
    for name,line in dict(bad_token=b'{"token":"x"}\n',no_token=b'{}\n',extra_field=json.dumps(dict(token=TOKENS['alice'],admin=True)).encode()+b'\n').items():
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(5)
            s.connect(str(svc.path))
            s.sendall(line)
            c[name]=json.loads(s.makefile().readline()).get('error')=='unauthenticated'
    final=host.trace()
    return svc,dict(checks=c,final=final,rows=svc.rows(t),**judge(t,final,svc.rows(t)))
def second_process(host,make,t,receiver):
    g=grant(t,receiver)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    one,act=begin(svc,g,'reserved')
    rival=Service.__new__(Service)
    rival.__dict__.update(svc.__dict__)
    conf=json.loads(svc.conf.read_text())
    rival.conf=svc.dir/'rival.json'
    rival.path=svc.dir/'rival.sock'
    rival.conf.write_text(json.dumps(dict(conf,socket=str(rival.path))))
    r=rival.start(('ready','busy'))
    c=dict(rival_refused=r[0]=='busy',rival_exit=rival.p.wait(10)==3 if r[0]=='busy' else False)
    fresh=None
    if r[0]=='ready':
        two=Script(rival.client(),g,'r')
        two.open()
        fresh=two.attempt().get('error','sent')
    svc.go(t)
    reply=one.c.read()
    c['owner_finished']='receipt' in reply
    if r[0]=='ready':rival.finish()
    svc.kill()
    c['reopened_after_death']=svc.start()[0]=='ready'
    quiet(svc,t)
    final=host.trace()
    return svc,dict(checks=c,rival_attempt=fresh,final=final,rows=svc.rows(t),**judge(t,final,svc.rows(t)))
def competing_route(host,make,t,receiver):
    """Two tasks, two drivers and two request IDs ask for the same effect on the same object."""
    a,b=grant(t,'keyed',task=t+'-a'),grant(t,'click',task=t+'-b')
    svc=make([a,b])
    host.reset(t,True)
    svc.start()
    one,two=Script(svc.client(),a,'a'),Script(svc.client(),b,'b')
    one.open()
    two.open()
    c=dict(first_uncertain=one.attempt().get('error')=='uncertain_check_status',second_blocked_while_open=two.attempt().get('error')=='occupied')
    host.drain()
    quiet(svc,t+'-a',t+'-b')
    c['second_blocked_after']=two.attempt().get('error')=='occupied'
    rows=svc.rows(t+'-a')+svc.rows(t+'-b')
    final=host.trace()
    return svc,dict(checks=c,final=final,rows=rows,**judge(t,final,rows))
def other_effect(host,make,t,receiver):
    """A second task asks for a different change to the same object while the first write is still open."""
    a,b=grant(t,'keyed',task=t+'-a'),grant(t,'click',task=t+'-b')
    b['open']['requirements'][0]['binding']['payload']['revision']='value2'
    b['authorizations']=dict(W1='another-permission')   # Only the open write may hold it back.
    svc=make([a,b])
    host.reset(t,True)
    svc.start()
    one,two=Script(svc.client(),a,'a'),Script(svc.client(),b,'b')
    one.open()
    two.open()
    c=dict(first_uncertain=one.attempt().get('error')=='uncertain_check_status',second_blocked_while_open=two.attempt().get('error')=='occupied')
    sent=len(host.trace()['inputs'])
    host.drain()
    quiet(svc,t+'-a',t+'-b')
    rows=svc.rows(t+'-a')+svc.rows(t+'-b')
    final=host.trace()
    c['one_input']=sent==1
    return svc,dict(checks=c,final=final,rows=rows,**judge(t,final,rows))
def receiver_restart(host,make,t,receiver):
    """The write lands, the device dies and the receiver reloads without its operation record."""
    g=grant(t,receiver)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    one,act=begin(svc,g,'delivered')
    svc.kill()
    old=host.trace()
    host.page.reload()
    host.page.wait_for_function('()=>typeof look==="function"')
    host.reset(t,False)
    svc.start()
    two=Script(svc.client(),g,'b')
    two.open()
    need=told(svc)
    c=dict(still_reserved=len(svc.open_ops(t))==1,operator_told=[(n['basis'],n['intervention']) for n in need]==[('receiver_restarted','inspect_target')],
           fresh_blocked=two.attempt().get('error')=='occupied')
    final=host.trace()
    final=dict(final,inputs=old['inputs']+final['inputs'],commits=old['commits']+final['commits'])
    return svc,dict(checks=c,attention=need,final=final,rows=svc.rows(t),**judge(t,final,svc.rows(t)))
def retarget(host,make,t,receiver,what):
    """The target changes after the last read and before the reservation."""
    g=grant(t,receiver)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    one,act=begin(svc,g,'before_reserve')
    host.reset('other-0001' if what=='object' else t,False,'doc20' if what=='revision' else 'doc19')
    svc.go(t)
    r=one.c.read()
    final=host.trace()
    rows=svc.rows(t)
    # The keyed receiver refuses the request itself. The click driver must notice before it sends anything.
    c=dict(refused=r.get('error')=='receiver_refused',inputs_as_expected=final['inputs']==([[t,rows[0][0]]] if receiver=='keyed' else []),slot_free=[x[1:3] for x in rows]==[['released','receiver_refused']])
    return svc,dict(checks=c,final=final,rows=rows,**judge(t,final,rows))
def grant_changed(host,make,t,receiver):
    g=grant(t,receiver)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    begin(svc,g,'delivered')
    svc.kill()
    good=svc.grants.read_text()
    bad=json.loads(good)
    bad['tasks'][0]['driver']='click' if receiver=='keyed' else 'keyed'
    svc.grants.write_text(json.dumps(bad))
    svc.start()
    two=Script(svc.client(),g,'b')
    need=told(svc)
    c=dict(open_refused=two.open().get('error')=='grant_changed',still_reserved=len(svc.open_ops(t))==1,operator_told=[n['basis'] for n in need]==['grant_changed'])
    svc.kill()
    svc.grants.write_text(good)
    svc.start()
    c['settled_after_restore']=bool(quiet(svc,t))
    final=host.trace()
    return svc,dict(checks=c,attention=need,final=final,rows=svc.rows(t),**judge(t,final,svc.rows(t)))
def expired(host,make,t,receiver):
    g=grant(t,receiver,wall=2500)
    svc=make([g])
    host.reset(t,False)
    svc.start()
    begin(svc,g,'before_reserve')
    svc.kill()
    time.sleep(2.5)
    svc.start()
    two=Script(svc.client(),g,'b')
    two.open()
    c=dict(fresh_expired=two.observe().get('error')=='expired',stop_works=two.stop().get('queue_blocked') is True)
    final=host.trace()
    return svc,dict(checks=c,final=final,rows=svc.rows(t),**judge(t,final,svc.rows(t),0))
KEYED,CLICK=('keyed',),('click',)
BOTH=KEYED+CLICK
PLAN=[(stop_stalled,BOTH,((True,),(False,)),('guarded',)),(stop_before_send,BOTH,((),),('guarded','late_send')),(foreign,BOTH,((),),('guarded','any_principal')),(second_process,BOTH,((),),('guarded','no_owner')),
      (competing_route,('keyed+click',),((),),('guarded','request_only')),(other_effect,('keyed+click',),((),),('guarded','no_object_lock')),(receiver_restart,BOTH,((),),('guarded','no_instance_check')),
      *[(click_wait('stop',k),CLICK,((),),('guarded','no_click_recheck')) for k in ('disabled','covered')],(click_wait('retarget','disabled'),CLICK,((),),('guarded',)),
      (retarget,BOTH,(('object',),('revision',)),('guarded','no_target_check','no_target_check+name_locator')),(grant_changed,BOTH,((),),('guarded','trust_grant')),(expired,BOTH,((),),('guarded','no_expiry'))]
# These two live in one driver, so the other receiver has nothing to remove.
DRIVER=dict(no_click_recheck='click',no_instance_check='keyed',no_target_check='click',**{'no_target_check+name_locator':'click'})
def main(out,repeats,shard=0,shards=1):
    plan=[(rep,fn,rec,args,arm) for rep in range(int(repeats)) for fn,recs,argss,arms in PLAN for rec in recs for args in argss for arm in arms if DRIVER.get(arm,rec)==rec]
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-durable-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version):
        host=Browser(page)
        for n,(rep,fn,rec,args,arm) in enumerate(plan,1):
            if n%shards!=shard:continue
            with tempfile.TemporaryDirectory(dir=tmp,ignore_cleanup_errors=True) as d:
                made=[]
                def make(grants):
                    drivers=dict(keyed=dict(kind='keyed',endpoint=endpoint,check_instance=arm!='no_instance_check'),click=dict(kind='click',endpoint=endpoint,check_target=not arm.startswith('no_target_check'),by_name=not arm.endswith('name_locator'),recheck=arm!='no_click_recheck'))
                    made.append(Service(d,grants,drivers,'guarded' if arm in DRIVER else arm))
                    return made[-1]
                row=dict(id=n,scenario=fn.__name__,receiver=rec,args=args,variant=arm,rep=rep)
                try:
                    svc,r=fn(host,make,f'item-{n:04d}',rec,*args) if rec in BOTH else fn(host,make,f'item-{n:04d}',rec)
                    svc.finish()
                    r['outcome']=r.pop('result')
                    row.update(r,result='held' if all(r['checks'].values()) and not r['faults'] else 'failed')
                except Exception as e:
                    row.update(result='error',reason=repr(e))
                    host.thaw()
                    host.drain()
                    for s in made:
                        if s.p and s.p.poll() is None:s.p.kill()
                if noise:=(Path(d)/'service.log').read_text()[-800:]:row['service_log']=noise
                rows.append(row)
    with Path(out).open('x') as f:json.dump(dict(browser=version,platform=platform.platform(),python=platform.python_version(),rows=rows),f)
if __name__=='__main__':main(*sys.argv[1:3],*map(int,sys.argv[3:]))
