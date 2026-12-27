"""Isolated negative controls. Each class removes one guard and keeps the others. Never import this from a real service."""
import sqlite3,os
from ledger import Ledger,digest
from device import Device
class PerRequest(Ledger):
    def effect(self,binding,op,authorization):return digest([authorization,op])
class RequestOnly(Device):
    """Guard removed: one effect, one operation. Only request IDs are deduplicated. One open write per object stays."""
    ledger_type=PerRequest
    def occupied(self,db,task):return False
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
VARIANTS=dict(guarded=Device,request_only=RequestOnly,quiet_release=QuietRelease,forget_stop=ForgetStop,amnesia=Amnesia,any_principal=AnyPrincipal,no_owner=NoOwner,late_send=LateSend,trust_grant=TrustGrant,no_expiry=NoExpiry,no_object_lock=NoObjectLock,binding_identity=BindingIdentity,per_binding=PerBinding)
