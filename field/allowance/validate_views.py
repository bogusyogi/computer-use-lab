"""Schema and semantic checks over inert service receipts. Needs jsonschema with draft 2020-12."""
from copy import deepcopy
from pathlib import Path
import json
from jsonschema import Draft202012Validator

HERE=Path(__file__).resolve().parent
schema=json.loads((HERE.parents[1]/"journey/report-view.schema.json").read_text())
Draft202012Validator.check_schema(schema)
validate=Draft202012Validator(schema)
frames=json.loads((HERE/"views.json").read_text())


def coherent(x):
    g=x["goal"]
    v=x["next_view"]
    effects=g["effects"]
    if set(g["satisfied"])!={k for k,d in effects.items() if d["outcome"]=="verified"}:
        return False
    if set(g["open"])!=set(effects)-set(g["satisfied"]):return False
    if set(g["uncertain"])!={k for k,d in effects.items() if d["outcome"] in ("unknown","prompt","partial")}:
        return False
    if ("note" in g["satisfied"] or effects["note"]["available"]) and "archive" not in g["satisfied"]:
        return False
    if v["selection"] is not None and v["selection"]>=v["choices"]:return False
    if any(d["available"] and v["phase"]!="ready" for d in effects.values()):return False
    if (v["next"]=="complete") != (not g["open"] and v["phase"]!="cancelled"):return False
    if (v["next"]=="review_note") != (effects["note"]["permission"]=="review"):return False
    if (v["next"]=="cancelled") != (v["phase"]=="cancelled"):return False
    for d in effects.values():
        if d["consumed"]+d["reserved"]+d["available"]>d["limit"]:return False
    return True


def valid(x):
    return validate.is_valid(x) and coherent(x)


def change(x,path,value):
    out=deepcopy(x)
    fields=path.split(".")
    node=out
    for f in fields[:-1]:node=node[f]
    if value is ...:del node[fields[-1]]
    else:node[fields[-1]]=value
    return out


if __name__=="__main__":
    count=0
    for case,trace in frames.items():
        for name,frame in trace.items():
            assert valid(frame),(case,name)
            count+=1
    bad=[
        ("version","report-view/2"),("ok",1),("receipt.accepted",False),("receipt.call","other"),
        ("receipt.request","private-request"),("receipt",{}),("goal",None),
        ("goal.satisfied",["note"]),("goal.uncertain",["archive"]),("goal.open",[]),
        ("goal.open",["note","note"]),("goal.effects.note",...),("goal.effects.extra",{}),
        ("next_view.generation",True),("next_view.stop_epoch",-1),("next_view.phase","done"),
        ("next_view.choices",1),("next_view.selection",5),("next_view.next","review_note"),
        ("next_view.next","complete"),("next_view.next","cancelled"),("next_view.path","private-doc")]
    for path,value in (("reserved",1),("consumed",1),("authorized",None),("limit",2),("available",0),
                       ("payload",None),("object",None),("destination",None),("key",None),
                       ("outcome","verified"),("permission","unverified"),("extra","leak")):
        bad.append(("goal.effects.archive."+path,value))
    source=frames["ordinary"]["authorized"]
    for path,value in bad:
        assert not valid(change(source,path,value)),path
    bad_reserve=change(frames["ordinary"]["archive_pending"],"goal.effects.archive.reserved",0)
    bad_cancel=change(frames["cancel_late"]["end"],"next_view.next","complete")
    bad_note=change(frames["ordinary"]["end"],"goal.effects.archive",frames["ordinary"]["selected"]["goal"]["effects"]["archive"])
    bad_note["goal"].update(satisfied=["note"],open=["archive"])
    for wrong in (bad_reserve,bad_cancel,bad_note):assert not valid(wrong)
    print(count,"valid snapshots and",len(bad)+3,"rejected variations")
