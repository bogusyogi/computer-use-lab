"""Read-only list of held effects and the intervention each one needs.

python3 -B attention.py STORE   Works while the service runs, and after it is gone. It never changes or releases anything.
"""
import json,sqlite3,sys
NEED=dict(
    receiver_queue=('wait_or_stop','The receiver accepted the write and has not applied it. Let it finish, or stop the task so the receiver cancels it.'),
    no_authoritative_absence=('inspect_target','The target looks unchanged, but nothing proves that the input is not still on its way. Inspect the target. Do not send it again.'),
    receiver_restarted=('inspect_target','The receiver restarted and lost its record of this operation. Compare its saved state with the binding below.'),
    shared_target=('inspect_target','Someone else can write to this target, so a changed value proves nothing. Compare its history with the binding below.'),
    driver_unavailable=('restore_target','The driver cannot reach the target. Bring the same target back. The device then checks again by itself.'),
    grant_changed=('restore_grant','The host changed this grant while the write was open. Restore the original grant to let the device finish.'),
    grant_missing=('restore_grant','The host removed this grant while the write was open. Restore it to let the device finish.'),
    write_unverified=('inspect_target','The save failed or its bytes differ from the draft. Inspect the file before doing anything else.'),
    not_checked=('wait','The device has not checked this operation yet. Start the service.'))
def held(store):
    db=sqlite3.connect(f'file:{store}?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    try:
        out=[]
        for r in db.execute("select o.*,t.principal,t.revoked from operation o join task t on t.id=o.task where o.phase='reserved' order by o.rowid"):
            events=[(e['ms'],e['kind'],json.loads(e['detail'])) for e in db.execute("select ms,kind,detail from event where task=? and kind in ('reserved','held') order by n",(r['task'],))]
            why=[d['basis'] for _,k,d in events if k=='held' and d['op']==r['id']]
            basis=why[-1] if why else 'not_checked'
            step,text=NEED.get(basis,('inspect_target','The outcome is unknown. Inspect the target. Do not send it again.'))
            out.append(dict(record_version=1,operation=r['id'],task=r['task'],principal=r['principal'],request=r['request'],since_ms=next(m for m,k,d in events if k=='reserved' and d['op']==r['id']),
                            basis=basis,intervention=step,instruction=text,blocks='every write to the same object',stopped=bool(r['revoked']),binding=json.loads(r['binding'])))
        return out
    finally:db.close()
def blocking(store):
    """Operations a person closed whose input is not yet ruled out. Each one blocks new writes to its object."""
    db=sqlite3.connect(f'file:{store}?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    try:
        return [dict(operation=r['id'],task=r['task'],driver=json.loads(r['before'])['driver'],binding=json.loads(r['binding']),
                     clears='when the device has proof, or the driver can show its target was replaced')
                for r in db.execute("select o.* from operation o left join follow f on f.operation=o.id where o.phase in ('attested_applied','attested_not_applied') and f.operation is null order by o.rowid")]
    finally:db.close()
if __name__=='__main__':print(json.dumps(dict(held=held(sys.argv[1]),blocking=blocking(sys.argv[1])),indent=1))
