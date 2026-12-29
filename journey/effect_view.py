"""Typed, redacted report projections. Read them in the transaction that wrote or read the job."""
import hashlib
import json
import time
from archive_receipt import identifier
from dispatch import digest
import note_authority

CHANGES=frozenset(("begin","choose","allow","take_back","cancel","resume","hush","approve_note"))
REQUIREMENTS=("archive","note")


def tag(*fields):
    b=json.dumps(["effect-view-v1",*fields],sort_keys=True,allow_nan=False,separators=(",",":")).encode()
    return hashlib.sha256(b).hexdigest()


def project(c,job,ack=None):
    if not c.in_transaction:
        raise RuntimeError("a consistent job snapshot is required")
    j=c.execute("select * from jobs where id=?",(job,)).fetchone()
    if not j:return None
    epoch=c.execute("select stop_epoch from voice_input where one=1").fetchone()[0]
    goal=json.loads(j["goal"])
    choices=json.loads(j["choices"] or "[]")
    pick=j["pick"]
    item=choices[pick] if type(pick) is int and 0<=pick<len(choices) else None
    site,doc=goal.get("site"),goal.get("document")
    # Cancellation advances the conversational generation. The prior effect keeps its original identity.
    revision=j["generation"]-int(j["state"]=="cancelled")
    origin=dict(j,generation=revision)
    key=digest(origin,item,doc) if item and site and doc else None
    grant=c.execute("select * from yes where job=? and generation=?",(job,revision)).fetchone()
    bound=bool(grant and key and grant["content"]==key)
    saved=c.execute("select * from note_review where job=?",(job,)).fetchone()
    fresh=note_authority.review(c,origin,key) if saved and key else None
    archive=c.execute("select operation from archive_proof where job=?",(job,)).fetchone()
    proof=bool(archive and key and archive[0]==identifier(key))
    steps={x["name"]:x["state"] for x in c.execute("select name,state from steps where job=?",(job,))}
    now=time.time()
    offered=note_authority.offer(c,j) is not None
    effects={}
    for name in REQUIREMENTS:
        state=steps.get("archive" if name=="archive" else "save")
        verified=proof and steps.get("archive")=="proven" and state=="proven"
        if verified:result="verified"
        elif state is None:result="unattempted"
        elif state in ("not sent","not done"):result="held"
        elif state=="prompt":result="prompt"
        elif state=="partial":result="partial"
        else:result="unknown"
        reserved=int(result in ("unknown","prompt"))
        consumed=int(result in ("verified","partial") or
                     (result=="held" and (name=="note" or (bound and grant["state"]=="used"))))
        authority=int(bound) if bound or not (grant or reserved or consumed) else None
        if reserved or consumed:permission="closed"
        elif j["state"]=="cancelled":permission="revoked"
        elif not key:permission="unselected"
        elif not grant:permission="unverified" if state or steps else "awaiting"
        elif not bound:permission="unverified"
        elif grant["state"] in ("taken back","void"):permission="revoked"
        elif name=="note" and saved:
            if not fresh:permission="unverified"
            elif offered:permission="review"
            elif fresh["state"] in ("withdrawn","void"):permission="revoked"
            elif fresh["state"]!="given":permission="closed"
            elif fresh["until"]<=now:permission="expired"
            elif j["state"]=="ready" and proof:permission="available"
            else:permission="closed"
        elif grant["until"]<=now:permission="expired"
        elif j["state"]!="ready" or state:permission="closed"
        elif name=="archive":permission="available" if grant["state"]=="given" else "closed"
        elif not proof or steps.get("archive")!="proven":permission="waiting"
        else:permission="available" if grant["state"]=="used" else "closed"
        destination=site if name=="archive" else doc
        effects[name]=dict(key=tag("allowance",name,key) if key else None,
            object=tag("object",site,item["id"]) if item and item.get("id") else None,
            destination=tag("destination",destination) if destination else None,
            payload=tag("payload",name,item if name=="archive" else item.get("ref")) if key else None,
            limit=1,authorized=authority,reserved=reserved,consumed=consumed,
            available=int(permission=="available"),permission=permission,outcome=result)
    satisfied=[name for name in REQUIREMENTS if effects[name]["outcome"]=="verified"]
    unmet=[name for name in REQUIREMENTS if name not in satisfied]
    uncertain=[name for name in REQUIREMENTS if effects[name]["outcome"] in ("unknown","partial","prompt")]
    phase=j["state"]
    if phase=="cancelled":next_op="cancelled"
    elif uncertain:next_op="reconcile"
    elif not unmet:next_op="complete"
    elif offered:next_op="review_note"
    elif phase=="choose":next_op="select"
    elif phase=="confirm":next_op="confirm"
    elif phase in ("working","ready"):next_op="observe"
    else:next_op="held"
    view=dict(job=job,generation=j["generation"],stop_epoch=epoch,phase=phase,
              choices=len(choices),selection=pick,next=next_op)
    return dict(version="report-view/1",ok=True if ack is None else ack["accepted"],receipt=ack,
                goal=dict(satisfied=satisfied,open=unmet,uncertain=uncertain,effects=effects),next_view=view)
