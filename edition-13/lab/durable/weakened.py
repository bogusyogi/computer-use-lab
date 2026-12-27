"""Isolated negative controls. Each class removes one guard. Never import this from a real service."""
import os
from ledger import Ledger,digest
from device import Device
class PerRequest(Ledger):
    """Deduplicates request IDs only. The effect key carries the operation."""
    def effect(self,binding,op):return digest([binding,op])
    def resource(self,binding,op):return op
class RequestOnly(Device):
    ledger_type=PerRequest
    def allowance(self,db,task,assume=None):
        a=super().allowance(db,task,assume)
        # The balance also forgets anything the current request did not do.
        return a if assume else dict(a,reserved=0,consumed=0,pending=[])
class QuietRelease(Device):
    """Treats an unchanged screen as proof that nothing was sent."""
    def settle(self,op,task,rid,found,live=False):
        if found['state'] in ('unknown','queued'):found=dict(state='never',basis='never_delivered',evidence={})
        return super().settle(op,task,rid,found,live)
class ForgetStop(Device):
    """Keeps revocation in memory. A restart loses it."""
    def __init__(self,store,*a,**k):
        import sqlite3
        if os.path.exists(store):
            db=sqlite3.connect(store)
            if db.execute("select count(*) from sqlite_master where name='task'").fetchone()[0]:
                db.execute('drop trigger if exists stop_is_final')
                db.execute('update task set revoked=0')
            db.commit()
            db.close()
        super().__init__(store,*a,**k)
class Amnesia(Device):
    """Edition 12 behavior. A fresh table on every start."""
    def __init__(self,store,*a,**k):
        for s in ('','-wal','-shm'):
            if os.path.exists(str(store)+s):os.unlink(str(store)+s)
        super().__init__(store,*a,**k)
VARIANTS=dict(guarded=Device,request_only=RequestOnly,quiet_release=QuietRelease,forget_stop=ForgetStop,amnesia=Amnesia)
