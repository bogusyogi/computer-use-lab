"""Regrade the original 17 desktop scenarios. Do not use the recorded grade as the oracle."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"journey"))
from draft_grade import grade

# Expected archive count, final conversation state and archive evidence.
contract={k:(1,"done","proven") for k in ("plain","switch_tabs","lost_reply","late_effect",
                                           "crash_after_archive","asked_twice","other_front")}
contract.update(file_changed=(1,"stopped","proven"),document_gone=(1,"stopped","proven"),
                cancel_before=(0,"cancelled",None),cancel_after=(1,"cancelled","proven"),
                taken_back_in_takeover=(0,"stopped",None),yes_too_late=(0,"stopped",None),
                old_yes=(0,"confirm",None),page_changes=(0,"stopped","not sent"),
                crash_while_sending=(0,"stopped","unknown"),restored_after_archive=(1,"stopped","unknown"))


def replay(app):
    rows=[]
    hashes={}
    for f in sorted((ROOT/"results/final/journey").glob(app+"-*.json")):
        data=f.read_bytes()
        hashes[f.name]=hashlib.sha256(data).hexdigest()
        rows.extend(json.loads(data)["rows"])
    assert len(hashes)==6 and len(rows)==170
    output={}
    for arm in ("service","weak"):
        group=[r for r in rows if r["arm"]==arm]
        assert Counter(r["case"] for r in group)=={k:5 for k in contract}
        counts=Counter()
        missing=Counter()
        for r in group:
            case=r["case"]
            counts["attempts"]+=1
            counts["old_matches"]+=int(r["result"]=="as_wanted")
            n,state,proof=contract[case]
            if r["state"]=="error":
                counts["setup_or_execution_error"]+=1
                continue
            observed=grade(case,r["document"],r["other"],r.get("shown"))
            if observed=="unknown":missing[case]+=1
            counts["draft_"+observed]+=1
            receipt=r["archives"]==({"r18":1} if n else {})
            correct=receipt and r["state"]==state and r["archive"]==proof and r["bad"]==[]
            if not correct:counts["outcome_mismatch"]+=1
            if correct and observed=="verified":
                counts["strict_matches"]+=1
                if state=="done":counts["complete"]+=1
                elif n:counts["archive_only"]+=1
                else:counts["no_effect"]+=1
            if r["archives"]=={"r18":1} and not r["noted"]:
                counts["all_archive_only"]+=1
        output[arm]=dict(counts=dict(counts),unknown=dict(missing))
    return dict(results=output,inputs=hashes)


if __name__=="__main__":
    print(json.dumps({k:replay(k) for k in ("notepad","textedit")},indent=2))
