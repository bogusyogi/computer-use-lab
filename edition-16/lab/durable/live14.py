"""Edition 14's new rules against a real Chromium button and a real GTK button.

python3 -B live14.py OUTPUT MODE REPEATS [SHARD SHARDS]     MODE is browser or gtk. Unprivileged user.
The target's own event log counts the writes. A row is held when every check passes and oracle-style counting agrees.
"""
import itertools,json,platform,sys,tempfile
from contextlib import nullcontext
from pathlib import Path
import attention,shards
from harness import Service,Script,Browser,Client,TOKENS,chromium,grant,wait
from device import token_hash
OPERATOR='olga-lab-token'
def task(item,driver,name,authorization,payload='value1',**k):
    g=grant(item,driver,task=name,authorization=authorization,operators=['olga'],**k)
    g['open']['requirements'][0]['binding']['payload']['revision']=payload
    return g
class Run:
    def __init__(self,host,make,driver):self.host,self.make,self.driver=host,make,driver
    def start(self,tasks,hold=False):
        self.item=tasks[0]['open']['requirements'][0]['object']
        self.host.reset(self.item,hold)
        self.svc=self.make(tasks)
        grants=json.loads(self.svc.grants.read_text())
        self.svc.grants.write_text(json.dumps(dict(grants,operators=dict(olga=token_hash(OPERATOR)))))
        self.tasks={g['open']['scope']:g for g in tasks}
        self.svc.start()
    def writer(self,name,prefix):
        s=Script(self.svc.client(),self.tasks[name],prefix)
        r=s.open()
        assert 'error' not in r,r
        return s
    def attempt(self,name,prefix):return self.writer(name,prefix).attempt().get('error','confirmed')
    def restart(self):
        self.svc.kill()
        self.svc.start()
    def operator(self,q):
        c=Client.__new__(Client)
        import socket
        c.s=socket.socket(socket.AF_UNIX)
        c.s.settimeout(20)
        c.s.connect(str(self.svc.path))
        c.r=c.s.makefile('rb')
        c.s.sendall(json.dumps(dict(operator_token=OPERATOR)).encode()+b'\n')
        try:return c(q)
        finally:c.close()
    def inputs(self):return len(self.host.trace()['inputs'])
    def effects(self):return len(self.host.trace()['commits'])
    def held(self):
        wait(lambda:(h:=self.operator(dict(verb='held'))['held']) and h[0]['basis']!='not_checked',6)
        return self.operator(dict(verb='held'))['held']
    def decide(self,decision='not_applied'):
        h=self.held()[0]
        return self.operator(dict(verb='settle',operation=h['operation'],saw=h['saw'],decision=decision,evidence=dict(kind='inspection',statement='Lab operator looked at the counter.')))
    def killed_before_send(self,name):
        """A write admitted and never delivered: the plain held case."""
        s=self.writer(name,'a')
        act=s.action(s.observe())
        self.svc.arm('reserved',name)
        s.c.send(act)
        self.svc.at('reserved',name)
        self.restart()

def same_authorization(r,t):
    r.start([task(t,r.driver,t+'-a','one'),task(t,r.driver,t+'-b','one')])
    c=dict(first=r.attempt(t+'-a','a')=='confirmed')
    r.restart()
    c.update(second_route_refused=r.attempt(t+'-b','b')=='occupied',one_effect=r.effects()==1)
    return c,1
def new_authorization(r,t):
    r.start([task(t,r.driver,t+'-a','one'),task(t,r.driver,t+'-b','two')])
    c=dict(first=r.attempt(t+'-a','a')=='confirmed')
    r.restart()
    c.update(second_accepted=r.attempt(t+'-b','b')=='confirmed',two_effects=r.effects()==2,neither_again=[r.attempt(t+'-a','c'),r.attempt(t+'-b','d')]==['occupied','occupied'])
    return c,2
def new_authorization_behind_held(r,t):
    r.start([task(t,r.driver,t+'-a','one'),task(t,r.driver,t+'-b','two')],hold=True)
    c=dict(first_uncertain=r.attempt(t+'-a','a')=='uncertain_check_status',second_waits=r.attempt(t+'-b','b')=='occupied')
    r.restart()
    c['still_waits']=r.attempt(t+'-b','c')=='occupied'
    r.host.drain()
    c.update(settled=bool(wait(lambda:not r.svc.open_ops(t+'-a'),4)),then_accepted=r.attempt(t+'-b','d')=='confirmed',two_effects=r.effects()==2)
    return c,2
def two_writes(r,t):
    g=task(t,r.driver,t+'-a','one')
    w=g['open']['requirements'][0]
    g['open']['requirements']=[w,dict(w,key='W2',binding=dict(w['binding'],payload=dict(w['binding']['payload'],revision='value2')))]
    g['authorizations']=dict(W1='one',W2='two')
    r.start([g])
    def write(s,key):
        v=s.observe()
        node,=[n for n in v['nodes'] if n['ref'].endswith(':'+key)]
        a=s.action(v)
        a.update(requirement=key,allowance_id='allow-'+key,op=dict(kind=s.verb,ref=node['ref']))
        reply=s.send(a)
        return reply.get('error') or reply['receipt']['goal']['state']
    s=r.writer(t+'-a','a')
    c=dict(first=write(s,'W1')=='running')
    r.restart()
    s=r.writer(t+'-a','b')
    c.update(spent=write(s,'W1')=='occupied',second=write(s,'W2')=='verified',two_effects=r.effects()==2)
    return c,2
def decided_stays_spent(r,t):
    """The object's lock is lifted first, honestly, so that only the spent authorization can refuse the second route."""
    receiver='keyed' if r.driver=='click' else r.driver   # A keyed page refuses another instance, so a reload fences it.
    verb=dict(verb='select') if receiver=='keyed' else {}
    r.start([task(t,receiver,t+'-a','one',**verb),task(t,receiver,t+'-b','one',**verb)],hold=receiver=='keyed')
    if receiver=='keyed':
        c=dict(first_uncertain=r.attempt(t+'-a','a')=='uncertain_check_status')
        r.restart()
    else:
        r.killed_before_send(t+'-a')
        c={}
    c.update(held=len(r.held())==1,recorded=r.decide().get('recorded') is True)
    if receiver=='keyed':
        r.host.page.reload()
        r.host.page.wait_for_function('()=>typeof look==="function"')
    else:r.host.restart()
    r.host.reset(t,False)
    c.update(same_authorization_refused=r.attempt(t+'-b','b')=='occupied',nothing_sent=r.inputs()==0)
    return c,0
def decided_blocks_object(r,t):
    """The input was queued in the target, which then reloads. The operator says it did not happen and authorizes again."""
    r.start([task(t,r.driver,t+'-a','one'),task(t,r.driver,t+'-b','two')],hold=True)
    c=dict(first_uncertain=r.attempt(t+'-a','a')=='uncertain_check_status')
    r.restart()
    c['recorded']=r.decide().get('recorded') is True
    if r.driver=='click':
        r.host.page.reload()
        r.host.page.wait_for_function('()=>typeof look==="function"')
        r.host.reset(t,False)
    c.update(new_authorization_blocked=r.attempt(t+'-b','b')=='object_suspect',no_new_input=r.inputs()==(0 if r.driver=='click' else 1))
    return c,0
def late_landing(r,t):
    r.start([task(t,r.driver,t+'-a','one'),task(t,r.driver,t+'-b','two')],hold=True)
    c=dict(first_uncertain=r.attempt(t+'-a','a')=='uncertain_check_status')
    r.restart()
    c['recorded']=r.decide().get('recorded') is True
    r.host.drain()   # The original write lands after the operator said it had not.
    c['contradiction_recorded']=bool(wait(lambda:r.operator(dict(verb='held'))['contradicted'],5))
    c.update(one_effect=r.effects()==1,no_receipt='receipt' not in r.writer(t+'-a','z').status())
    c.update(then_accepted=r.attempt(t+'-b','b')=='confirmed',two_effects=r.effects()==2)
    return c,2
SCENARIOS=dict(same_authorization=(same_authorization,('guarded','effect_per_operation')),new_authorization=(new_authorization,('guarded','binding_identity')),
    new_authorization_behind_held=(new_authorization_behind_held,('guarded','no_object_lock')),two_writes=(two_writes,('guarded','task_wide_slot')),
    decided_stays_spent=(decided_stays_spent,('guarded','reissue')),decided_blocks_object=(decided_blocks_object,('guarded','no_suspect')),late_landing=(late_landing,('guarded','no_follow')))
def main(out,mode,repeats,shard=0,shards_=1):
    driver=dict(browser='click',gtk='gtk')[mode]
    plan=[(rep,name,arm) for rep in range(int(repeats)) for name,(_,arms) in SCENARIOS.items() for arm in arms]
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-live14-',ignore_cleanup_errors=True) as tmp,(chromium(tmp) if mode=='browser' else nullcontext((None,None,None))) as (endpoint,page,version):
        if mode=='browser':
            host=Browser(page)
            drivers=dict(click=dict(kind='click',endpoint=endpoint),keyed=dict(kind='keyed',endpoint=endpoint))
        else:
            from gtk_host import Gtk
            host=Gtk(tmp)
            drivers=dict(gtk=dict(kind='gtk',socket=host.path))
        for n,(rep,name,arm) in enumerate(plan,1):
            if n%shards_!=shard:continue
            row=dict(id=n,scenario=name,receiver=driver,variant=arm,rep=rep)
            with tempfile.TemporaryDirectory(dir=tmp,ignore_cleanup_errors=True) as d:
                made=[]
                def make(tasks):
                    made.append(Service(d,tasks,drivers,arm))
                    return made[-1]
                r=Run(host,make,driver)
                try:
                    checks,effects=SCENARIOS[name][0](r,f'item-{n:04d}')
                    trace=host.trace()
                    faults=[]
                    if len(trace['commits'])>effects:faults.append('more_effects_than_authorized')
                    if any(x[0]!=r.item for x in trace['commits']+trace['inputs']) or trace.get('decoy'):faults.append('wrong_target')
                    r.svc.finish()
                    row.update(checks=checks,final=trace,faults=faults,result='held' if all(checks.values()) and not faults else 'failed')
                except Exception as e:
                    row.update(result='error',reason=repr(e)[-400:])
                    for s in made:
                        if s.p and s.p.poll() is None:s.p.kill()
                host.drain()
                if row['result']!='held' and (log:=Path(d)/'service.log').exists():row['service_log']=log.read_text()[-500:]
            rows.append(row)
        if mode=='gtk':host.close()
    with Path(out).open('x') as f:json.dump(dict(mode=mode,browser=version,platform=platform.platform(),python=platform.python_version(),sources=shards.sources('live14.py'),rows=rows),f)
if __name__=='__main__':main(*sys.argv[1:4],*map(int,sys.argv[4:]))
