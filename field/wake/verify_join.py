"""Check saved outcomes from the active Store and host together."""
from pathlib import Path
import json
rows=json.loads(Path(__file__).with_name("join.json").read_text())
by={r["case"]:r for r in rows}
assert len(rows)==len(by)==12
accepted={"fresh","older_charge","admitted_live","late_stop","accepted_lost","acknowledged"}
for k,r in by.items():
    assert r["copy_controls"]==0 and r["source_controls"]==int(k in ("stop","late_stop"))
    assert r["stale_count"]==r["stale_effect"]=="held"
    assert r["accepted"]==int(k in accepted)
    assert r["final"]["stopped"]==(k in ("stop","late_stop"))
    want="accepted" if k in accepted else "unknown" if k=="admitted_lost" else "revoked" if k=="stop" else "bound"
    assert r["final"]["state"]==want
    assert (r["new_owner"]==2)==(k in ("fresh","older_charge","spent","later_surface"))
    assert r["fresh_effect"]==("accepted" if k in ("fresh","older_charge") else "held")
for k in ("new_account","unverified_clock","later_surface"):
    assert by[k]["final"]["active"] is False
for k in ("older_charge","spent"):
    assert by[k]["copy_requests"]==0 and by[k]["old_id"]=="already counted"
    assert by[k]["final"]["remaining"]==0
assert by["older_charge"]["new_id"]=="counted" and by["spent"]["new_id"]=="held"
assert by["spent"]["source_requests"]==2 and by["spent"]["new_store_total"]==0
for k in ("admitted_live","late_stop"):
    assert by[k]["readback"]=="unknown" and by[k]["final"]["state"]=="accepted"
assert by["accepted_lost"]["source_effect"]=="unknown" and by["accepted_lost"]["readback"]=="accepted"
assert by["admitted_lost"]["source_effect"]==by["admitted_lost"]["readback"]=="unknown"
print("12 joined Store and host projections verified")
