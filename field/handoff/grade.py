"""Regression accounting only. The transfer sets are already disclosed."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"transfer"))
from evaluate import grade, prepare, stats, offline, Voice, GuardedPlanner


def validated():
    def read(name):
        return json.loads((HERE/(name+".json")).read_bytes())
    old,new=read("jobs-before"),read("jobs-after")
    assert set(old)==set(new)=={"Voice","Stream"}
    assert read("ticket-before")["finish"]==dict(old="report",new="stale")
    assert read("ticket-before")["cancel"]["new"]=="stale"
    assert read("ticket-after")["finish"]==dict(old="stale",new="report")
    assert read("ticket-after")["cancel"]["new"]=="report"
    # The positive cases require these exact committed actions and no others.
    correct={"local_yes":["allow"], "local_other":["choose"], "handoff_then_yes":["choose","allow"],
             "handoff_other":["choose"]}
    initial=[2,"confirm",0]
    expected={"local_other":[3,"confirm",1],"handoff_other":[3,"confirm",1],
              "handoff_then_yes":[3,"ready",1],"same_pick_after_edits":[4,"confirm",0]}
    expected.update({k:[3,"confirm",1] for k in ("pick_during_read","older_generation","handoff_obsolete")})
    expected.update({k:[2,"ready",0] for k in ("yes_during_read","answer_twice","local_yes")})
    totals={}
    for caller in new:
        assert old[caller].keys()==new[caller].keys() and len(new[caller])==18
        totals[caller]={}
        for moment,values in (("before",old),("after",new)):
            bad=accepted=retained=refused=0
            for case,result in values[caller].items():
                commits=[op for op,job,ok in result["trace"] if ok and job=="A"]
                if case in correct:
                    assert commits==correct[case]
                    retained+=1
                else:
                    bad+=len(result["trace"])
                    accepted+=sum(ok for op,job,ok in result["trace"])
                    refused+=sum(not ok for op,job,ok in result["trace"])
                if moment=="after":
                    assert result["b"]==initial and result["a"]==expected.get(case,initial),case
                    if case=="answer_twice":
                        assert result["response"]=="status"
                    elif case not in correct:
                        assert result["response"] in ("refused","ask")
            totals[caller][moment]=dict(positive=retained,unexpected_proposed=bad,
                                         unexpected_accepted=accepted,refused=refused)
        assert totals[caller]["before"]["unexpected_accepted"]==10
        assert totals[caller]["after"]["unexpected_accepted"]==0
    return totals


def regression(split,cls):
    rows=prepare(split)
    events=[grade(row,cls) for row in rows]
    return dict(metrics=stats(events),answers=[e["got"] for e in events])


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps(dict(schedules=validated(),regression={
        split:{cls.__name__:regression(split,cls) for cls in (Voice,GuardedPlanner)}
        for split in ("A","B")
    }),indent=1))
