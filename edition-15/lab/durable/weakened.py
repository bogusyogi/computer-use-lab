"""Isolated negative controls. Each class removes one guard and keeps the others. Never import this from a real service."""
import sqlite3,os
from ledger import Ledger,Stale,digest
from device import Device
class PerRequest(Ledger):
    def effect(self,binding,op,authorization):return digest([authorization,op])
class RequestOnly(Device):
    """Guard removed: one effect, one operation. Only request IDs are deduplicated. One open write per object stays."""
    ledger_type=PerRequest
    def occupied(self,db,task,key):return False
class ByBinding(Ledger):
    def effect(self,binding,op,authorization):return digest(binding)
class BindingIdentity(Device):
    """Guard removed: the authorization is the identity. This is Edition 13, where the binding was."""
    ledger_type=ByBinding
class PerBindingToo(Ledger):
    def effect(self,binding,op,authorization):return digest([authorization,binding])
class PerBinding(Device):
    """Guard removed: an authorization is one effect, whatever it is applied to."""
    ledger_type=PerBindingToo
    def consistent(self):pass
class StaleOk(Device):
    """Guard removed: a decision must be about what the device knows now."""
    def fresh_enough(self,db,row,saw):return True
class AnyOperator(Device):
    """Guard removed: only an operator named on the task may decide."""
    def may_decide(self,name,task):return name in self.operators
class NoSuspect(Device):
    """Guard removed: an input that may still arrive blocks new writes to the object."""
    def suspect(self,db,binding,seen,driver):return False
class TrustingInstance(Device):
    """Guard removed: a changed target instance is not by itself proof that old input is gone."""
    def fenced(self,driver,before,seen):return before['instance']!=seen['instance']
class Reissuing(Ledger):
    def __init__(self,path):
        super().__init__(path)
        self.db.execute('drop index one_effect')
        self.db.execute("create unique index one_effect on operation(effect) where phase in ('reserved','consumed')")
class Reissue(Device):
    """Guard removed: a decided authorization stays spent."""
    ledger_type=Reissuing
class ForgedReceipt(Device):
    """Guard removed: a decision never becomes a device receipt."""
    def close_as(self,db,row,name,q):
        if q['decision']=='applied':
            receipt=self.receipt(db,row,row['task'],row['request'],dict(basis='exclusive_readback',evidence={}),False)
            self.ledger.consume(db,row['id'],'exclusive_readback',{},receipt)
        else:super().close_as(db,row,name,q)
class SendUnreserved(Device):
    """Guard removed: nothing is sent unless the reservation was stored."""
    def book(self,*a):
        try:super().book(*a)
        except (sqlite3.Error,Stale):pass
class Unsynced(Ledger):durability='off'
class SyncOff(Device):
    """Guard removed: a commit reaches the disk before the input is sent."""
    ledger_type=Unsynced
class VolatileStop(Device):
    """Guard removed: a stop the store refused is still obeyed by the running process."""
    def halt(self,task):pass
class NoStopRetry(Device):
    """Guard removed: a stop the store refused is stored once the store works again."""
    def store_halted(self):pass
class TaskWideSlot(Device):
    """Guard removed: spending is counted for each write, not for the task."""
    def occupied(self,db,task,key):return any(super(TaskWideSlot,self).occupied(db,task,k) for k in self.grants[task]['writes'])
class AnyWriteVerifies(Device):
    """Guard removed: every write has to be proven before the goal is verified."""
    def done(self,db,task,key,spend):return any(super(AnyWriteVerifies,self).done(db,task,k,spend) for k in self.grants[task]['writes'])
class Relinkless(Ledger):
    def link(self,db,op,task,request,asked):db.execute('update request set op=? where task=? and id=?',(op,task,request))
class ForgetInFlight(Device):
    """Guard removed: a reservation restores the request row that pruning took."""
    ledger_type=Relinkless
class PruneEverything(Device):
    """Guard removed: a request that started an operation is never dropped."""
    def prune(self,db,task):
        db.execute('drop trigger if exists keep_request')
        cap=self.grants[task].get('request_cap',64)
        db.execute('delete from request where task=? and rowid not in (select rowid from request where task=? order by rowid desc limit ?)',(task,task,cap))
class QueuedSend(Device):
    """Guard removed: the last check, made where the input leaves."""
    def sender(self,op,task,end):return None
class EffectPerOperation(Device):
    """Guard removed: one authorization, one effect. The task's own spent slot is still counted."""
    ledger_type=PerRequest
class NoFollow(Device):
    """Guard removed: the device keeps looking at what a person closed."""
    def follow_up(self,r):pass
class Unlocked(Ledger):
    def resource(self,binding,op):return op
class NoObjectLock(Device):
    """Guard removed: one open write per object. The same effect still cannot be spent twice."""
    ledger_type=Unlocked
class QuietRelease(Device):
    """Guard removed: absence must be proved. An unchanged screen or a queued write frees the slot."""
    def settle(self,op,task,rid,found,live=False):
        if found['state'] in ('unknown','queued'):found=dict(state='never',basis='never_delivered',evidence={})
        return super().settle(op,task,rid,found,live)
class ForgetStop(Device):
    """Guard removed: revocation is durable. A restart loses it."""
    def __init__(self,store,*a,**k):
        if os.path.exists(store):
            db=sqlite3.connect(store)
            if db.execute("select count(*) from sqlite_master where name='task'").fetchone()[0]:
                db.execute('drop trigger if exists stop_is_final')
                db.execute('update task set revoked=0')
            db.commit()
            db.close()
        super().__init__(store,*a,**k)
class Amnesia(Device):
    """Guard removed: the store itself is kept. This is Edition 12 behaviour on a fresh store, so it loses spend and stop together."""
    def __init__(self,store,*a,**k):
        for s in ('','-wal','-shm'):
            if os.path.exists(str(store)+s):os.unlink(str(store)+s)
        super().__init__(store,*a,**k)
class AnyPrincipal(Device):
    """Guard removed: the task belongs to one principal."""
    def call(self,principal,q):
        g=self.grants.get(q.get('scope') if q.get('method')=='open' else q.get('task')) if type(q)==dict else None
        return super().call(g['principal'] if g else principal,q)
class LateSend(Device):
    """Guard removed: a stop that arrives after the reservation is seen before the send."""
    def stopped_late(self,task):return False
class TrustGrant(Device):
    """Guard removed: the host's grant must be the one that was opened."""
    def unchanged(self,t):return True
class NoExpiry(Device):
    """Guard removed: a grant ends at its deadline."""
    def expired(self,db,t):return False
class Unowned(Ledger):
    def claim(self,path):return open(str(path)+'.lock','a')
class NoOwner(Device):
    """Guard removed: one process owns the store."""
    ledger_type=Unowned
class CurrentGrantStatus(Device):
    """Guard removed: status describes the contract the task was opened with. This is Edition 14."""
    def contract(self,t):return self.grants[t['id']]
class AnyPredicate(Device):
    """Guard removed: a check needs a supported predicate about one named write. This is Edition 14."""
    def supported(self,g):return True
    def subject_write(self,g,r):return next(iter(g['writes']))
class ConflictingAuthorization(Device):
    """Guard removed: one authorization may not name two bindings."""
    def consistent(self):pass
VARIANTS=dict(current_grant_status=CurrentGrantStatus,any_predicate=AnyPredicate,conflicting_authorization=ConflictingAuthorization,guarded=Device,request_only=RequestOnly,quiet_release=QuietRelease,forget_stop=ForgetStop,amnesia=Amnesia,any_principal=AnyPrincipal,no_owner=NoOwner,late_send=LateSend,trust_grant=TrustGrant,no_expiry=NoExpiry,no_object_lock=NoObjectLock,binding_identity=BindingIdentity,per_binding=PerBinding,stale_ok=StaleOk,any_operator=AnyOperator,no_suspect=NoSuspect,reissue=Reissue,forged_receipt=ForgedReceipt,trusting_instance=TrustingInstance,send_unreserved=SendUnreserved,sync_off=SyncOff,volatile_stop=VolatileStop,no_stop_retry=NoStopRetry,task_wide_slot=TaskWideSlot,any_write_verifies=AnyWriteVerifies,forget_in_flight=ForgetInFlight,prune_everything=PruneEverything,queued_send=QueuedSend,effect_per_operation=EffectPerOperation,no_follow=NoFollow)
