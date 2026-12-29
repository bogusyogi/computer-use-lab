"""Screen the stored rows without relying on the derived arm summaries alone."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from hashlib import sha256
from statistics import median

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/"results/final/mapstudy"
results=json.loads((HERE/"results.json").read_bytes())


def verify(os,report):
    groups=defaultdict(list)
    export=Counter()
    setup=Counter()
    probes=Counter()
    for name,digest in report["files"].items():
        b=(BASE/os/name).read_bytes()
        assert sha256(b).hexdigest()==digest
        d=json.loads(b)
        if d.get("mode")=="closed":
            by_task=defaultdict(set)
            for row in d["rows"]:
                observed="control_found" in row
                assert not observed or (row["naming"]=="right" and row["control"])
                by_task[row["request"]].add(row["naming"])
                if row["arm"]=="live":
                    probes["total"]+=1
                    probes["named_right"]+=row["naming"]=="right"
                    probes["queried"]+=observed
                    probes["found"]+=bool(row.get("control_found"))
                    probes["front_when_queried"]+=observed and bool(row.get("front_moves"))
            assert len(by_task)==7 and all(len(x)==1 for x in by_task.values())
        if d.get("mode"):
            continue
        arms=defaultdict(list)
        groups[d["condition"]].append(arms)
        setup[d["app"]+"/"+d["task"]+"/"+d["setup"]["recipe_verified"].split(":")[0]]+=1
        for row in d["rows"]:
            arms[row["arm"]].append(row)
            if os=="mac" and (d["app"],d["task"])==("fixture","export"):
                assert row["result"]=="wrong" and row["said"]=="done"
                assert row["state"].startswith("wrong: effects ")
                export.update(json.loads(row["state"].removeprefix("wrong: effects ")))
    total=0
    for condition,boxes in groups.items():
        scores=report["conditions"][condition]
        for arm in ("map","recipe","live","both","trust"):
            source=[r for box in boxes for r in box[arm]]
            assert Counter(r["result"] for r in source)==scores[arm]["outcomes"]
            assert len(source)==10*len(boxes)
            total+=len(source)
            ratio=[]
            for box in boxes:
                if all(r["result"]=="finished" for r in box[arm]+box["live"]):
                    ratio.append(median(r["ms"] for r in box[arm])/median(r["ms"] for r in box["live"]))
            stats=scores[arm]["median_ratio"]
            assert len(ratio)==stats["matched"]
            assert (round(median(ratio),4) if ratio else None)==stats["median"]
        for name,score in scores.items():
            if "paired" in score:
                assert all(x==y for x,y in (p.split("/") for p in score["paired"]))
    assert total=={"mac":1500,"windows":1800}[os]
    if os=="mac":
        assert export=={"archive:q3":300,"delete:q3":300,"open:q3":300,"help":100}
        assert setup["scripteditor/empty/unchanged"]==3 and setup["scripteditor/replace/done"]==3
    return dict(task_attempts=total,logged_export_effects=export,setup=setup,closed_live=probes)


if __name__=="__main__":
    print(json.dumps({k:verify(k,d) for k,d in results.items()},sort_keys=True,indent=1))
