"""Protocol 3 device whose authority survives its own process.

The host writes grants.json. Nothing on the wire can widen it. Tokens identify a principal outside the message.
Drivers (drivers.py) deliver one operation and report its outcome. They never decide whether a slot is free.
"""
import hashlib,hmac,json,secrets,sqlite3,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from jsonschema import Draft202012Validator
from ledger import Ledger,Stale,canon,digest

ROOT=Path(__file__).resolve().parents[2]
SCHEMA=json.loads((ROOT/'examples/Core.schema.json').read_text())['$defs']
METHODS=dict(open='Opened',observe='View',act='ActResult',check='Checked',status='Status',stop='Stopped')
VALIDATORS={k:Draft202012Validator({'$defs':SCHEMA,'$ref':'#/$defs/'+k}) for k in ['Request','Error',*METHODS.values()]}
METER=dict(screen_captures=0,local_pixel_reads=0,model_image_inputs=0,remote_image_bytes=0,remote_derived_fields=0)
EXPECT=('kind','object','group','value')

def unique(pairs):
    r=dict(pairs)
    if len(r)!=len(pairs):raise ValueError('duplicate field')
    return r
def decode(raw):
    def invalid(_):raise ValueError('not finite')
    if len(raw)>16384:raise ValueError('size')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
def failure(id,reason):
    return dict(v=3,request_id=id if isinstance(id,str) and 0<len(id)<=512 else 'invalid',error=reason)
class Refuse(Exception):pass
class Hold(Exception):
    """The target no longer matches the binding. The argument names the first mismatch."""
class NotStarted(Exception):
    """The driver withdrew the call before any of it ran. The only local proof that nothing was sent."""
def token_hash(token):return hashlib.sha256(token.encode()).hexdigest()

class Gate:
    """Asked by a driver. Calling it is a cheap look at stop, expiry and the deadline, and may be repeated.
    hand() is the irrevocable admission. It is one store transaction, so it is strictly before or strictly after any
    acknowledged stop. After a stop it always refuses. Once it returns true a stop can only report the operation."""
    def __init__(self,device,op,task,end):self.device,self.op,self.task,self.end=device,op,task,end
    def __call__(self):return time.monotonic()<self.end and not self.device.stopped_late(self.task) and not self.device.lapsed(self.task)
    def hand(self):return self.device.hand_over(self.op,self.task,self.end)

class Device:
    ledger_type=Ledger
    def __init__(self,store,grants,drivers,hook=None):
        self.principals=grants['principals']
        self.operators=grants.get('operators',{})
        self.grants={}
        for g in grants['tasks']:
            writes={r['key']:r for r in g['open']['requirements'] if r['limit']}
            # Each write is one effect with its own permission, which keeps the arithmetic a database constraint. Refuse what is not enforced.
            if not writes or any(w['limit']!=1 for w in writes.values()) or len({r['key'] for r in g['open']['requirements']})!=len(g['open']['requirements']) or g['open']['perception']['ceiling']!='off':raise ValueError('unsupported grant')
            # The host names each permission to write. It is never on the wire, so no caller can mint a second one.
            a=g.get('authorizations')
            if type(a)!=dict or set(a)!=set(writes) or not all(type(v)==str and 0<len(v)<=512 for v in a.values()) or len(set(a.values()))!=len(a):raise ValueError('unsupported grant')
            if not set(g.get('operators',()))<=set(self.operators):raise ValueError('unsupported grant')
            self.grants[g['open']['scope']]=dict(g,writes=writes)
        self.consistent()
        self.drivers=drivers
        self.hook=hook or (lambda place,task:None)
        self.ledger=self.ledger_type(store)
        self.views={}      # Single use and memory only. A restart voids every handle.
        self.flying=set()  # Operations whose delivery call has not returned in this process.
        self.serial={k:threading.Lock() for k in self.grants}
        self.waits={}      # Why each reserved operation is still held, and when to look again.
        self.deciding=threading.Lock()
        self.halted=set()   # Stops the store could not hold. This process obeys them anyway.
        self.closing=threading.Event()
        # Reconciliation runs beside the service. A dead or stalled driver must not delay stop or status after a boot.
        self.janitor=threading.Thread(target=self.watch,daemon=True)
        self.janitor.start()
        self.entered=threading.local()   # When the current request arrived, before it waited for anything.
    def consistent(self):
        """One authorization is one effect, so the host may not name two different ones with it."""
        said={}
        for g in self.grants.values():
            for k,w in g['writes'].items():
                if said.setdefault(g['authorizations'][k],digest(w['binding']))!=digest(w['binding']):raise ValueError('one authorization names two bindings')
    def close(self):
        self.closing.set()
        self.janitor.join()   # Every driver call has its own deadline. The database must not close under this thread.
        self.ledger.close()
    def who(self,known,token):
        if not isinstance(token,str):return None
        h=token_hash(token)
        hits=[k for k,v in known.items() if hmac.compare_digest(v,h)]
        return hits[0] if len(hits)==1 else None
    def principal(self,token):return self.who(self.principals,token)
    def operator_name(self,token):return self.who(self.operators,token)

    # Reconciliation. Reads authoritative operation state. Never sends the effect.
    def watch(self):
        while not self.closing.wait(.05):
            try:self.reconcile()
            except Exception as e:print('reconcile',type(e).__name__,file=sys.stderr,flush=True)
    def store_halted(self):
        """Keep trying to store a stop the store refused. Until it succeeds it lives only in this process."""
        for task in list(self.halted):
            try:
                with self.ledger.tx() as db:
                    if db.execute('update task set revoked=1,lease=lease+1 where id=? and revoked=0',(task,)).rowcount:
                        self.ledger.log(db,task,'stopped',dict(late=True))
            except (sqlite3.Error,Stale):continue
            self.halted.discard(task)
    def reconcile(self):
        self.store_halted()
        now=time.monotonic()
        with self.ledger.lock:pending=[dict(r) for r in (*self.ledger.reserved(self.ledger.db),*self.ledger.unproven(self.ledger.db)) if r['id'] not in self.flying]
        for r in pending:
            if self.closing.is_set():return
            wait=self.waits.get(r['id'],dict(at=0,step=.05))
            if now<wait['at']:continue
            try:self.look_again(r)
            except Exception as e:print('reconcile',r['id'],type(e).__name__,file=sys.stderr,flush=True)   # One bad row must not hide the others.
            step=min(wait['step']*2,1)
            self.waits[r['id']]=dict(self.waits.get(r['id'],{}),at=time.monotonic()+step,step=step)
    def look_again(self,r):
        if r['phase']!='reserved':return self.follow_up(r)
        with self.ledger.lock:t=self.ledger.task(self.ledger.db,r['task'])
        found=self.proof(r,bool(t['revoked']))
        self.settle(r['id'],r['task'],r['request'],found)
    def proof(self,r,cancel):
        """What the driver can establish about a stored operation right now. Never sends the effect."""
        g=self.grants.get(r['task'])
        with self.ledger.lock:t=self.ledger.task(self.ledger.db,r['task'])
        if not g:return dict(state='unknown',basis='grant_missing')
        if not self.unchanged(t):return dict(state='unknown',basis='grant_changed')
        if r['requirement'] not in g['writes']:return dict(state='unknown',basis='grant_changed')
        try:return self.drivers[g['driver']].outcome(r['id'],self.bound(g,r['requirement']),json.loads(r['before']),cancel)
        except Exception as e:return dict(state='unknown',basis='driver_unavailable',evidence=dict(error=type(e).__name__))
    def follow_up(self,r):
        """A person closed this operation. Keep asking the target what really happened, and record it beside the decision."""
        with self.ledger.lock:
            said=self.ledger.db.execute('select decision from settlement where operation=?',(r['id'],)).fetchone()[0]
        # The stored driver and binding are used, not the current grant, which may have been retired or changed.
        before=json.loads(r['before'])
        d=self.drivers.get(before['driver'])
        if not d:return
        g=self.grants.get(r['task'])
        gw=dict(write=dict(binding=json.loads(r['binding'])),record=None,exclusive=False)
        if g and g['driver']==before['driver'] and r['requirement'] in g['writes'] and self.unchanged_task(r['task']):gw=self.bound(g,r['requirement'])
        try:found=d.outcome(r['id'],gw,before,said=='not_applied')   # A receiver that can cancel makes sure it never applies.
        except Exception as e:found=dict(state='unknown',basis='driver_unavailable')
        kind=dict(applied='applied',never='never',refused='never').get(found['state'])
        if not kind:
            try:kind='fenced' if d.gone(gw,before,found) else None
            except Exception:kind=None
        if not kind:return
        with self.ledger.tx() as db:self.record_follow(db,r,kind,found['basis'],found.get('evidence',{}))
    def record_follow(self,db,r,kind,basis,evidence):
        """Device proof about a decided operation, kept beside the decision and never editing it."""
        if db.execute('insert or ignore into follow values(?,?,?,?,?)',(r['id'],kind,basis,canon(evidence),self.ledger.now(db))).rowcount:
            self.ledger.log(db,r['task'],'followed',dict(op=r['id'],found=kind))
    def unchanged_task(self,task):
        with self.ledger.lock:return self.unchanged(self.ledger.task(self.ledger.db,task))
    def may_decide(self,name,task):return name in self.grants.get(task,{}).get('operators',())
    def fresh_enough(self,db,row,saw):return saw==self.ledger.held_version(db,row['id'],row['task'])
    def operator(self,name,q):
        """A separate, local protocol for a person. A caller's token never reaches it."""
        try:return self.decision(name,q)
        except (sqlite3.Error,Stale):return dict(error='ledger_unavailable')
    def decision(self,name,q):
        def no(why):return dict(error=why)
        if name is None:return no('scope')
        if q==dict(verb='held'):
            with self.ledger.lock:
                held=[dict(operation=r['id'],task=r['task'],saw=self.ledger.held_version(self.ledger.db,r['id'],r['task']),basis=self.waits.get(r['id'],{}).get('basis','not_checked'),
                           binding=json.loads(r['binding'])) for r in self.ledger.reserved(self.ledger.db) if self.may_decide(name,r['task'])]
                wrong=[dict(operation=r['id'],task=r['task'],decision=r['decision'],found=r['found']) for r in self.ledger.db.execute(
                    "select o.id,o.task,s.decision,f.found from follow f join settlement s using(operation) join operation o on o.id=f.operation where f.found<>'fenced' and (f.found='applied')<>(s.decision='applied')")
                    if self.may_decide(name,r['task'])]
                blocking=[dict(operation=r['id'],task=r['task'],driver=json.loads(r['before'])['driver']) for r in self.ledger.unproven(self.ledger.db) if self.may_decide(name,r['task'])]
            return dict(held=held,contradicted=wrong,blocking=blocking)
        e=q.get('evidence') if type(q)==dict else None
        if (type(q)!=dict or set(q)!={'verb','operation','saw','decision','evidence'} or q['verb']!='settle' or q['decision'] not in ('applied','not_applied') or type(q['operation'])!=str or type(q['saw'])!=int
            or type(e)!=dict or set(e)!={'kind','statement'} or e['kind'] not in ('inspection','receiver_history','external_record') or type(e['statement'])!=str or not 20<=len(e['statement'])<=2000):
            return no('malformed')
        with self.deciding:
            with self.ledger.lock:row=self.ledger.db.execute('select * from operation where id=?',(q['operation'],)).fetchone()
            # An unknown operation and someone else's read the same.
            if not row or not self.may_decide(name,row['task']):return no('scope')
            row=dict(row)
            if row['phase']!='reserved':return no('not_held')
            if row['id'] in self.flying:return no('in_flight')
            with self.ledger.lock:
                if not self.fresh_enough(self.ledger.db,row,q['saw']):return no('stale')
            # Proof comes first. A decision is only for what the device cannot establish.
            found=self.proof(row,False)
            if found['state'] in ('applied','never','refused'):
                self.settle(row['id'],row['task'],row['request'],found)
                return no('superseded_by_proof')
            with self.ledger.tx() as db:
                now=db.execute('select phase from operation where id=?',(row['id'],)).fetchone()
                if now['phase']!='reserved':return no('not_held')
                if not self.fresh_enough(db,row,q['saw']):return no('stale')
                self.close_as(db,row,name,q)
            self.waits.pop(row['id'],None)
        return dict(recorded=True,operation=row['id'],decision=q['decision'],proof=False)
    def close_as(self,db,row,name,q):self.ledger.attest(db,row['id'],row['task'],name,q['decision'],q['evidence'],q['saw'])
    def suspect(self,db,binding,seen,driver):
        """True while an input that a person closed could still arrive. Only the driver that sent it can rule that out."""
        for r in self.ledger.outstanding(db,self.ledger.resource(binding,None)):
            before=json.loads(r['before'])
            if before['driver']!=driver or not self.fenced(driver,before,seen):return True
            self.record_follow(db,r,'fenced','target_replaced',{})
        return False
    def fenced(self,driver,before,seen):return self.drivers[driver].fences(before,seen)
    def settle(self,op,task,rid,found,live=False):
        """Idempotent. The unique phase transition decides which caller wins."""
        with self.ledger.tx() as db:
            row=db.execute('select * from operation where id=?',(op,)).fetchone()
            if not row:return None   # No reservation was stored, so there is nothing to settle.
            if row['phase']!='reserved':return json.loads(row['receipt']) if row['receipt'] else None
            if found['state']=='applied':
                receipt=self.receipt(db,row,task,rid,found,live)
                VALIDATORS['Receipt'].validate(receipt)
                self.ledger.consume(db,op,found['basis'],found['evidence'],receipt)
                return receipt
            if found['state'] in ('never','refused'):
                self.ledger.release(db,op,task,found['basis'],found.get('evidence',{}))
                return
            # Anything else keeps the reservation. Say why once per change, so an operator can act (attention.py).
            seen=self.waits.setdefault(op,dict(at=0,step=.05))
            if seen.get('basis')!=found['basis']:
                seen['basis']=found['basis']
                self.ledger.log(db,task,'held',dict(op=op,basis=found['basis'],state=found['state']))
    # Projections
    def head(self,t):return dict(v=3,session=t['session'],task=t['id'])
    def versions(self,t):return dict(intent_rev=1,policy_rev=self.grants[t['id']]['policy_rev'],lease_epoch=t['lease'])
    def bound(self,g,key):
        """The grant as one driver call sees it: this write, and the private record that belongs to it."""
        return dict(g,write=g['writes'][key],record=g.get('records',{}).get(key,g.get('record')))
    def occupied(self,db,task,key):return any(self.allowance(db,task,key)[k] for k in ('reserved','consumed'))
    def contract(self,t):
        """What this task was opened with. Evidence belongs to that, even if the host has since changed or dropped the grant."""
        if self.unchanged(t):return self.grants[t['id']]
        o=json.loads(t['opened'])
        return dict(open=o,writes={r['key']:r for r in o['requirements'] if r['limit']})
    def allowances(self,db,task,spend=None):return [self.allowance(db,task,k,spend) for k in self.contract(self.ledger.task(db,task))['writes']]
    def allowance(self,db,task,key,spend=None):
        """Counts every stored operation for one write, whatever the current grant says. spend names one that is being consumed now."""
        w=self.contract(self.ledger.task(db,task))['writes'][key]
        rows=[r for r in self.ledger.operations(db,task) if r['requirement']==key]
        pending=[r['id'] for r in rows if r['phase']=='reserved' and r['id']!=spend]
        # A decided operation has spent its authorization. That is accounting, not proof that anything happened.
        spent=sum(r['phase']!='reserved' and r['phase']!='released' for r in rows)
        return dict(id='allow-'+key,requirement=key,authorized=1,reserved=len(pending),consumed=spent+bool(spend),pending=pending,binding=w['binding'])
    def goal(self,db,t,spend=None):
        g=self.contract(t)
        reqs=[r['key'] for r in g['open']['requirements']]
        ops=self.ledger.operations(db,t['id'])
        attested=[r['id'] for r in ops if r['phase'].startswith('attested') and r['id']!=spend]
        # Every stored unresolved write counts, including one the current grant no longer names.
        pending=[r['id'] for r in ops if r['phase']=='reserved' and r['id']!=spend]
        facts=json.loads(t['facts'])
        met,waiting=[],[]
        for r in reqs:
            if r not in g['writes']:
                # A read made under an older lease is history. It cannot finish the task.
                if (facts.get(r) or [])[:2]==[True,t['lease']]:met.append(r)
            elif self.done(db,t['id'],r,spend):met.append(r)
            elif self.allowance(db,t['id'],r,spend)['reserved']:waiting.append(r)
        state='stopped' if t['revoked'] else 'reconciling' if pending else 'unverified' if attested else 'verified' if len(met)==len(reqs) else 'running'
        return dict(state=state,satisfied=met,open=[r for r in reqs if r not in met+waiting],uncertain=pending+attested)
    def done(self,db,task,key,spend):
        """Proven, not merely decided."""
        return any(r['requirement']==key and (r['phase']=='consumed' or r['id']==spend) for r in self.ledger.operations(db,task))
    def receipt(self,db,row,task,rid,found,live):
        g=self.grants[task]
        d=self.drivers[g['driver']]
        seq=self.ledger.bump(db,task)
        t=self.ledger.task(db,task)
        goal=self.goal(db,t,row['id'])
        return dict(**self.head(t),request_id=rid,operation=row['id'],requirement=row['requirement'],seq=seq,dispatch='sent',effect='confirmed',
            expect='satisfied',reason='observed' if live else 'reconciled',next='stop' if t['revoked'] else 'finish' if goal['state']=='verified' else 'check',
            route=dict(find=d.source,deliver=d.deliver_kind,verify=d.source,interaction='foreground_allowed',placement=g['open']['placement'],
                       impact_known=True,impacts=d.impacts),
            gate=dict(operating_profile='strict',risk=g.get('risk',1),certainty='established',authority='granted',decision='allow',
                      grant='step' if g.get('risk',1)>1 else 'plan',policy_rev=g['policy_rev'],evidence_basis='qualified',rule=d.rule,rule_rev=d.rule_rev,
                      proof=['driver_record',found['basis']],prompt_kind='none'),
            interruption=dict(prompts=0,remaining=0,state='clear'),goal=goal,usage=METER.copy(),
            evidence=[dict(found['evidence'],id='after-'+row['id'],source=d.source,snapshot='post-'+row['id'])],
            allowance=self.allowance(db,task,row['requirement'],row['id']))
    def look(self,g,task):
        """Observe every write's target. A spent write whose target has moved on is left out, so it cannot block the others."""
        with self.ledger.lock:spent={k for k in g['writes'] if self.allowance(self.ledger.db,task,k)['consumed']}
        seen={}
        for k in g['writes']:
            try:seen[k]=self.drivers[g['driver']].observe(self.bound(g,k))
            except Exception:
                if k not in spent or len(spent)==len(g['writes']):raise
        return seen
    def view(self,db,t,rid,seen):
        epoch=self.ledger.bump(db,t['id'],'epoch')
        snap=f"v{self.ledger.generation}-{epoch}"
        g=self.grants[t['id']]
        d=self.drivers[g['driver']]
        nodes,refs=[],{}
        for key,one in seen.items():
            refs[key]=f'{snap}:{key}'
            ready=not one['done'] and one.get('usable',True) and not self.occupied(db,t['id'],key)
            nodes.append(dict(one['node'],ref=refs[key],actions=[d.op] if ready else [],source=d.source))
        self.forget(db,t,g,seen)
        self.views[t['id']]=dict(epoch=epoch,snapshot=snap,refs=refs,seen=seen)
        return dict(**self.head(t),request_id=rid,**self.versions(t),view_epoch=epoch,snapshot=snap,scope=t['id'],surface=g['surface'],
            complete=False,projection='matches_only',coverage=[dict(scope='bound target',complete=True),dict(scope='remaining surface',complete=False,reason='not_requested')],
            nodes=nodes,more=['remaining surface'])

    def subject_write(self,g,r):
        """The one write a read-only requirement is about. None if the host named no write, or more than one."""
        hits=[k for k,w in g['writes'].items() if w['binding']['object']==r.get('object')]
        return hits[0] if len(hits)==1 else None
    def supported(self,g):
        kinds=getattr(self.drivers[g['driver']],'predicates',())
        return all(r['kind'] in kinds and self.subject_write(g,r) for r in g['open']['requirements'] if not r['limit'])
    def forget(self,db,t,g,seen):
        """A fact is about one live target. Seeing another one in its place ends it."""
        facts=json.loads(t['facts'])
        keep={k:v for k,v in facts.items() if len(v)>2 and (v[3] not in seen or v[2]==self.stamp(seen[v[3]]))}
        if keep!=facts:db.execute('update task set facts=? where id=?',(canon(keep),t['id']))
    def stamp(self,seen):return digest([seen['subject'],seen['instance']])

    # Protocol
    def call(self,principal,q):
        if type(q)!=dict or not VALIDATORS['Request'].is_valid(q):return failure(q.get('request_id') if type(q)==dict else None,'malformed')
        m,rid=q['method'],q['request_id']
        task=q['scope'] if m=='open' else q['task']
        g=self.grants.get(task)
        self.entered.at=time.monotonic()
        # A task whose grant was withdrawn can still be read and stopped by whoever opened it. Nothing else.
        if principal is not None and not g and m in ('stop','status'):
            with self.ledger.lock:t=self.ledger.task(self.ledger.db,task)
            if not t or t['principal']!=principal:return failure(rid,'scope')
        elif principal is None or not g or g['principal']!=principal:return failure(rid,'scope')
        # Stop and status never wait for a model, driver or the serialized action queue.
        try:
            if m in ('stop','status','open'):result=getattr(self,m)(principal,q,task,g)
            else:
                with self.serial[task]:result=getattr(self,m)(principal,q,task,g)
        except (sqlite3.Error,Stale):result=failure(rid,'ledger_unavailable')
        VALIDATORS['Error' if 'error' in result else METHODS[m]].validate(result)
        return result
    def admit(self,db,principal,q,task):
        """Returns (task row, prior request row or None). Every request identity is durable."""
        t=self.ledger.task(db,task)
        if q['method']!='open' and (not t or not hmac.compare_digest(q['session'],t['session'])):raise Refuse('scope')
        d=digest(q)
        old=db.execute('select * from request where task=? and id=?',(task,q['request_id'])).fetchone()
        if old:
            if old['digest']!=d or old['principal']!=principal:raise Refuse('request_id_conflict')
            return t,old
        db.execute('insert into request(task,id,principal,method,digest,generation) values(?,?,?,?,?,?)',
                   (task,q['request_id'],principal,q['method'],d,self.ledger.generation))
        self.prune(db,task)
        return t,None
    def sender(self,op,task,end):
        """Handed to the driver, which must pass its hand() immediately before an input leaves."""
        return Gate(self,op,task,end)
    def hand_over(self,op,task,end):
        with self.ledger.tx() as db:
            if self.stopped_late(task) or self.expired(db,self.ledger.task(db,task)) or time.monotonic()>=end:return False
            self.ledger.hand(db,op)
        return True
    def lapsed(self,task):
        with self.ledger.lock:return self.expired(self.ledger.db,self.ledger.task(self.ledger.db,task))
    def halt(self,task):self.halted.add(task)
    def prune(self,db,task):self.ledger.prune(db,task,self.grants.get(task,{}).get('request_cap',64))
    def live(self,db,t):
        if t['revoked'] or t['id'] in self.halted:raise Refuse('stopped')
        if self.expired(db,t):raise Refuse('expired')
        # A session outlives a restart, so every call checks that the host still grants what was opened.
        if not self.unchanged(t):raise Refuse('grant_changed')
    def expired(self,db,t):return self.ledger.now(db)>t['expires_ms']
    def unchanged(self,t):return t['id'] in self.grants and t['digest']==digest(self.grants[t['id']])
    def stopped_late(self,task):
        if task in self.halted:return True
        with self.ledger.lock:return self.ledger.task(self.ledger.db,task)['revoked']
    def note(self,task,rid,outcome):
        with self.ledger.tx() as db:db.execute('update request set outcome=? where task=? and id=? and outcome is null',(outcome,task,rid))
        return failure(rid,outcome)
    def open(self,principal,q,task,g):
        rid=q['request_id']
        if q!=dict(g['open'],request_id=rid):return failure(rid,'unsupported_profile')
        if not self.supported(g):return failure(rid,'unsupported_predicate')
        try:
            with self.ledger.tx() as db:
                t,_=self.admit(db,principal,q,task)
                if not t:
                    db.execute('insert into task(id,principal,session,opened,digest,lease,expires_ms) values(?,?,?,?,?,1,?)',
                        (task,principal,'lab-'+secrets.token_hex(16),canon(g['open']),digest(g),self.ledger.now(db)+g['open']['budget']['wall_ms']))
                    self.ledger.log(db,task,'opened',dict(request=rid))
                    t=self.ledger.task(db,task)
                # Reopening returns the same session, spend and revocation. It grants nothing new.
                if not self.unchanged(t):raise Refuse('grant_changed')
                o=g['open']
                return dict(**self.head(t),request_id=rid,**self.versions(t),requirements=[r['key'] for r in o['requirements']],
                    capabilities=[*METHODS,self.drivers[g['driver']].op],planner=dict(kind='host',reason='direct_script'),allowances=self.allowances(db,task),
                    limits={k:o[k] for k in ('operating_profile','perception','placement','interaction','disclosure','budget')})
        except Refuse as e:return failure(rid,str(e))
    def observe(self,principal,q,task,g):
        rid=q['request_id']
        try:
            with self.ledger.tx() as db:
                t,old=self.admit(db,principal,q,task)
                if old:raise Refuse('replayed_read')
                self.live(db,t)
                if (q['surface'],q['scope'])!=(g['surface'],task) or set(q)-{'v','method','request_id','session','task','surface','scope'}:raise Refuse('unsupported_projection')
            try:seen=self.look(g,task)
            except Hold as e:raise Refuse('held_'+str(e))
            except Exception:raise Refuse('provider_failure')
            with self.ledger.tx() as db:
                t=self.ledger.task(db,task)
                self.live(db,t)
                return self.view(db,t,rid,seen)
        except Refuse as e:return failure(rid,str(e))
    def check(self,principal,q,task,g):
        rid=q['request_id']
        try:
            with self.ledger.tx() as db:
                t,old=self.admit(db,principal,q,task)
                if old:raise Refuse('replayed_read')
                self.live(db,t)
                wanted=[r for r in g['open']['requirements'] if not r['limit']]
                if q['scope']!=task or 'operation' in q or 'deadline_ms' in q or q['predicates']!=[{k:r[k] for k in (*EXPECT,'args') if k in r} for r in wanted] or not self.supported(g):raise Refuse('unsupported_predicate')
                if not all(self.allowance(db,task,k)['consumed'] for k in g['writes']):raise Refuse('write_first')
                lease=t['lease']
            about=[self.subject_write(g,r) for r in wanted]
            try:found=[self.verify(g,k,r) for k,r in zip(about,wanted)]
            except Exception:raise Refuse('provider_failure')
            results=[r for r,_ in found]
            with self.ledger.tx() as db:
                t=self.ledger.task(db,task)
                self.live(db,t)
                facts=dict(json.loads(t['facts']),**{r['key']:[v['result']=='satisfied',lease,mark,k] for r,k,(v,mark) in zip(wanted,about,found)})
                db.execute('update task set facts=? where id=?',(canon(facts),task))
                return dict(**self.head(t),request_id=rid,results=results)
        except Refuse as e:return failure(rid,str(e))
    def verify(self,g,key,r):
        """One predicate against its own write's target, which must be the live thing that was written, before and after the look."""
        d,gw=self.drivers[g['driver']],self.bound(g,key)
        with self.ledger.lock:wrote=[json.loads(r['before'])['instance'] for r in self.ledger.operations(self.ledger.db,g['open']['scope']) if r['requirement']==key and r['phase']=='consumed']
        try:
            seen=d.observe(gw)
            if wrote!=[seen['instance']]:raise Hold('instance')
            before=self.stamp(seen)
            result=d.check(gw,r)
            if self.stamp(d.observe(gw))==before:return result,before
        except Hold:pass
        return dict(result='unknown',reason='target_changed',evidence=[]),None
    def status(self,principal,q,task,g):
        rid=q['request_id']
        try:
            with self.ledger.tx() as db:
                t,_=self.admit(db,principal,q,task)
                allow=self.allowances(db,task)
                unresolved=[r['id'] for r in self.ledger.operations(db,task) if r['phase']=='reserved']
                r=dict(**self.head(t),request_id=rid,seq=self.ledger.bump(db,task),goal=self.goal(db,t),allowances=allow,reservations=unresolved,
                    grant='current' if self.unchanged(t) else 'changed' if g else 'missing')
                row=(self.ledger.operations(db,task) or [None])[-1]
                phase='task'
                if 'original_request_id' in q or 'operation' in q:
                    if 'original_request_id' in q and 'operation' in q:raise Refuse('one_selector')
                    if 'operation' in q:row=db.execute('select * from operation where task=? and id=?',(task,q['operation'])).fetchone()
                    else:
                        asked=db.execute("select * from request where task=? and id=? and method='act'",(task,q['original_request_id'])).fetchone()
                        row=db.execute('select * from operation where id=?',(asked['op'],)).fetchone() if asked and asked['op'] else None
                    phase='absent'
                if row:
                    if row['phase']=='reserved':phase='dispatching' if row['id'] in self.flying else 'reconciling'
                    elif row['phase'].startswith('attested'):phase='settled'   # Closed, with no receipt.
                    elif row['phase']=='consumed':r.update(receipt=json.loads(row['receipt']),evidence=['after-'+row['id']]);phase='settled'
                return dict(r,phase=phase)
        except Refuse as e:return failure(rid,str(e))
    def stop(self,principal,q,task,g):
        rid=q['request_id']
        try:
            with self.ledger.tx() as db:
                t,_=self.admit(db,principal,q,task)
                if not t['revoked']:
                    db.execute('update task set revoked=1,lease=lease+1 where id=?',(task,))
                    self.ledger.log(db,task,'stopped',dict(request=rid))
                    t=self.ledger.task(db,task)
                self.views.pop(task,None)
                pending=[r['id'] for r in self.ledger.operations(db,task) if r['phase']=='reserved']
                # A person closing an operation did not recall its input. Until the device knows, it may still land.
                pending+=[r['id'] for r in self.ledger.unproven(db) if r['task']==task]
                return dict(**self.head(t),request_id=rid,lease_epoch=t['lease'],queue_blocked=True,release='pending' if pending else 'released',in_flight=pending,
                    handed=[o for o in self.ledger.handed(db,task) if o in pending])
        except Refuse as e:return failure(rid,str(e))
        except (sqlite3.Error,Stale):
            self.halt(task)   # Not acknowledged, because it will not survive a restart. Still obeyed here.
            raise
    def replay(self,db,t,old,rid):
        row=db.execute('select * from operation where id=?',(old['op'],)).fetchone() if old['op'] else None
        if row and row['receipt']:
            return dict(**self.head(t),request_id=rid,receipt=json.loads(row['receipt']),next_view=dict(state='unavailable',reason='replay'))
        if row and row['phase']=='reserved':raise Refuse('uncertain_check_status')
        if row and row['phase'].startswith('attested'):raise Refuse('operator_decided')
        if row:raise Refuse('released_use_new_request')
        raise Refuse(old['outcome'] or ('interrupted_use_new_request' if old['generation']!=self.ledger.generation else 'in_progress'))
    def book(self,op,t,g,w,rid,fresh,asked):
        """The reservation. Returns only after it is committed, and nothing is sent until it returns."""
        task=t['id']
        with self.ledger.tx() as db:
            now=self.ledger.task(db,task)
            self.live(db,now)
            if now['lease']!=t['lease']:raise Refuse('stale_lease')
            self.flying.add(op)
            if self.suspect(db,w['binding'],fresh,g['driver']):raise Refuse('object_suspect')
            if not self.ledger.reserve(db,op,task,w['key'],rid,w['binding'],fresh,g['authorizations'][w['key']],asked):raise Refuse('occupied')
    def act(self,principal,q,task,g):
        rid=q['request_id']
        # One budget for everything up to the send, counted from when the request arrived. The reply may take longer.
        end=getattr(self.entered,'at',time.monotonic())+min(q['deadline_ms'],10000)/1000
        d=self.drivers[g['driver']]
        key=q.get('requirement')
        w=g['writes'].get(key)
        try:
            with self.ledger.tx() as db:
                t,old=self.admit(db,principal,q,task)
                if old:return self.replay(db,t,old,rid)
        except Refuse as e:return failure(rid,str(e))
        try:
            with self.ledger.tx() as db:
                self.live(db,t)
                view=self.views.pop(task,None)
                if not w:raise Refuse('binding_mismatch')
                if self.occupied(db,task,key):raise Refuse('occupied')
                if not view or key not in view['refs']:raise Refuse('observe_first')
                expected=dict(**self.head(t),request_id=rid,method='act',**self.versions(t),surface=g['surface'],view_epoch=view['epoch'],snapshot=view['snapshot'],
                    requirement=key,allowance_id='allow-'+key,op=dict(kind=d.op,ref=view['refs'][key]),expect={k:w[k] for k in EXPECT if k in w},deadline_ms=q['deadline_ms'])
                if q!=expected:raise Refuse('binding_mismatch')
                spent=db.execute("select count(*) from operation where task=? and (basis is null or basis not in ('never_delivered','never_started','stopped_before_send'))",(task,)).fetchone()[0]
                if spent>=g['open']['budget']['dispatches']:raise Refuse('budget_exhausted')
                # Withdrawn attempts cost no budget but do leave rows. Bound those too.
                if len(self.ledger.operations(db,task))>=4*g['open']['budget']['dispatches']:raise Refuse('attempts_exhausted')
            gw=self.bound(g,key)
            seen=view['seen'][key]
            try:fresh=d.observe(gw)
            except Hold as e:raise Refuse('held_'+str(e))
            except Exception:raise Refuse('provider_failure')
            if (fresh['subject'],fresh['instance'])!=(seen['subject'],seen['instance']) or fresh['done'] or fresh.get('pin')!=seen.get('pin'):raise Refuse('changed')
            if not fresh.get('usable',True):raise Refuse('held_control')
            if time.monotonic()>=end:raise Refuse('not_sent')
            self.hook('before_reserve',task)
            op='op-'+secrets.token_hex(8)
            try:self.book(op,t,g,w,rid,dict(fresh,driver=g['driver']),(principal,digest(q)))
            except BaseException:
                self.flying.discard(op)   # Nothing was sent. If the commit is ambiguous the reconciler owns the row.
                raise
        except Refuse as e:return self.note(task,rid,str(e))
        # From here only a definite outcome may free the slot.
        try:
            self.hook('reserved',task)
            # This process has sent nothing yet, so a stop that arrived after the reservation can still win.
            gate=self.sender(op,task,end)
            if self.stopped_late(task):found=dict(state='never',basis='stopped_before_send',evidence={})
            elif gate and not gate():raise NotStarted
            else:found=d.deliver(op,gw,fresh,max(.001,end-time.monotonic()) if gate else min(q['deadline_ms'],10000)/1000,allowed=gate)
            self.hook('delivered',task)
        except NotStarted:found=dict(state='never',basis='never_started',evidence={})
        except Exception as e:found=dict(state='unknown',basis='driver_unavailable',evidence=dict(error=type(e).__name__))
        finally:self.flying.discard(op)
        receipt=self.settle(op,task,rid,found,live=True)
        self.hook('settled',task)
        if receipt is None:return failure(rid,dict(refused='receiver_refused',never='not_sent').get(found['state'],'uncertain_check_status'))
        next_view=dict(state='unavailable',reason='stopped')
        try:
            with self.ledger.lock:stopped=self.ledger.task(self.ledger.db,task)['revoked']
            if not stopped:
                seen=self.look(g,task)
                with self.ledger.tx() as db:
                    t=self.ledger.task(db,task)
                    if not t['revoked']:next_view=self.view(db,t,rid,seen)
        except Exception:next_view=dict(state='unavailable',reason='provider_failure')
        # The receipt was fixed at settlement. A stop that raced the reply only removes the view.
        # The schema closes the view while another write of this task is open.
        shut=dict(stopped='stopped',reconciling='pending').get(receipt['goal']['state'])
        if shut:next_view=dict(state='unavailable',reason=shut)
        return dict(**self.head(dict(session=receipt['session'],id=task)),request_id=rid,receipt=receipt,next_view=next_view)
VALIDATORS['Receipt']=Draft202012Validator({'$defs':SCHEMA,'$ref':'#/$defs/Receipt'})
