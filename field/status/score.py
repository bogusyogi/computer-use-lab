"""Report-only route, saved jobs, and competing scopes. Runs offline."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/"transfer"))
import fixture
from evaluate import stats,grade,prepare,offline
from callers import Voice,GuardedPlanner,ReportVoice,ReportGuarded
from report_status import requested,project


class WithSteps(fixture.Desk):
    """Give every arm the same typed effect entries required by the service contract."""
    def view(self):
        pair=dict(archive=dict(state="proven"),save=dict(state="proven"))
        return dict(super().view(),steps=pair if self.state=="done" else {})


def calls(rows):
    with patch.object(fixture,"Desk",WithSteps):
        table={}
        for cls in (Voice,ReportVoice,GuardedPlanner,ReportGuarded):
            events=[grade(row,cls) for row in rows]
            table[cls.__name__]=dict(metrics=stats(events),answers=[e["got"] for e in events])
        return table


def challenge():
    data=(HERE/"queries.tsv").read_bytes()
    assert sha256(data).hexdigest()=="f8b0be4679f884f064b7ac06bab083dd8e42c79b93653d159cbc5a1530061b13"
    c=Counter()
    families={}
    off=[]
    positive=[]
    for i,line in enumerate(data.decode().splitlines(),1):
        key,kind,words=line.split("\t")
        selected=requested(words)
        good=(key=="read")==selected
        c[key+("_correct" if good else "_wrong")]+=1
        families.setdefault(kind,Counter())["correct" if good else "wrong"]+=1
        if not good:
            off.append(i)
        if key=="read":
            positive.append(["status",("sales","ready","done","cancelled")[i%4],"status",words])
    assert len(positive)==48 and sum(c.values())==96
    return dict(detection=c,errors=off,families=families,direct=calls(positive))


def competing():
    files={"dev.tsv":2,**{("pointing"+n+".jsonl"):None for n in ("","2","3")}}
    output={}
    for path,index in files.items():
        data=(ROOT/"requests"/path).read_bytes()
        texts=[r.split("\t")[index] if index else json.loads(r)["said"] for r in data.decode().splitlines()]
        assert len(texts)==(37 if index else 120)
        output[path]=dict(n=len(texts),unique=len(set(texts)),sha256=sha256(data).hexdigest(),
                          claimed=[i for i,w in enumerate(texts,1) if requested(w)])
    return output


def evidence():
    data=json.loads((HERE.parent/"outcome/after.json").read_bytes())
    recovery=json.loads((HERE.parent/"reconcile/after.json").read_bytes())
    rows=[]
    for k,v in data.items():
        rows.append((k,v["end"],v["after"]))
    for k,v in recovery.items():
        for n,r in enumerate(v["resumes"],1):
            rows.append((k+"-"+str(n),r["state"],dict(archive=r["archive"],save=r["save"])))
    output=[]
    for label,phase,known in rows:
        view=dict(ok=True,job="report",generation=3,state=phase,
                  steps={key:dict(state=value,note="omitted") for key,value in known.items()})
        result=project("report",view)
        assert result and result["state"]==phase and "omitted" not in str(result)
        answer=result["answer"]
        assert set(result["steps"])==set(known)
        assert ("job completed" in answer)==(phase=="done")
        assert ("archive was verified" in answer)==(known.get("archive")=="proven")
        assert ("note was verified" in answer)==(known.get("save")=="proven")
        assert ("note is unconfirmed" in answer)==(known.get("save") in ("sent","unknown"))
        assert ("archive is unconfirmed" in answer)==(known.get("archive") in ("sent","unknown"))
        output.append(dict(scenario=label,answer=answer))
    assert len(output)==36
    return output


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps(dict(challenge=challenge(),competing=competing(),evidence=evidence(),
                          disclosed={k:calls(prepare(k)) for k in "AB"}),indent=1,sort_keys=True))
