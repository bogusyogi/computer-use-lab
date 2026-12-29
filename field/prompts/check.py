"""Check persisted lab outcomes and the conditional review path."""
from collections import Counter
import json
from pathlib import Path
from legacy import HERE


def load(name):
    return json.loads((HERE/(name+".json")).read_text())


logs=load("archived")
base=sum((Counter(r["outcomes"]) for r in logs["desktop"].values()),Counter())
assert base==dict(overwrote_outside_change=80,wrong_document=8,saved=200,nothing=176,
                  dispatch_done_without_intended_save=104)
assert len(logs["editor"])==5
early,late=load("before"),load("after")
assert len(early)==len(late)==9
for k in ("empty","zero","flag","container"):
    assert early[k]["initial"]["step"]=="proven" and early[k]["initial"]["lines"]==0
for k,v in late.items():
    assert v["response"]=="returned"
    for stage,r in v.items():
        if stage=="response":
            continue
        assert r["calls"]==1
        proven=k=="verified" or (k in ("late_reply","unclear_with_line") and stage=="after")
        assert r["step"]==("proven" if proven else "partial" if k=="file_only" else "unknown")
        assert r["state"]==("done" if proven else "stopped")
        assert not proven or r["lines"]==1

first=load("lost-before")
assert len(first)==3 and all(r["ordinary"]==1 and r["resumed"][0]["state"]=="done" for r in first.values())
new=load("results")
assert len(new)==21
for k,v in new.items():
    assert v["ordinary"]==0 and v["first"]["calls"]==1
    if k in first:
        assert v["first"]==first[k]["first"]
    else:
        assert v["first"]["state"]=="stopped"
        assert v["first"]["step"]==("not done" if k=="refused" else "prompt")
    for i,r in enumerate(v["resumed"]):
        assert r["calls"]==1
        if k in ("cleared","lost_then_clear") or (k=="check_then_clear" and i):
            assert (r["state"],r["step"],r["lines"])==("done","proven",1)
            assert "note was verified" in r["answer"]
        elif k=="cancel_after_sheet":
            assert (r["state"],r["evidence"])==("cancelled",0)
            assert "prompt" in r["says"][0]
        else:
            assert r["state"]=="stopped"
            assert r["step"]==("not done" if k=="refused" else "unknown" if k in first else "prompt")
        if r["step"]=="prompt":
            assert "prompt" in r["answer"] and "unconfirmed" in r["answer"]
print("464 earlier saves, 5 editor observations, 9 legacy replies, 21 prompt scenarios")
print(Counter(v["resumed"][-1]["state"] for v in new.values()))
