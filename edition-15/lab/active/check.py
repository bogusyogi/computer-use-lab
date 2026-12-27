"""Offline checks for both active observation experiments, standard library only."""
from pathlib import Path
import json
import sys
from collections import Counter


def verify(data):
    rows=data["trials"]
    extra="captures" in data
    assert len(rows)==(30 if extra else 80)
    assert all(n==10 for n in Counter(r["mode"] for r in rows).values())
    for left,right in zip(rows[::2],rows[1::2]):
        assert left["seed"]==right["seed"] and left["truth"]!=right["truth"]
        if not extra:
            assert left["arms"]["passive"]==right["arms"]["passive"]
    for arm,summary in data["summary"].items():
        totals=Counter()
        for row in rows:
            d=row["arms"][arm]
            mode=row["mode"]
            key="hold" if d["answer"] is None else "correct" if d["answer"]==row["truth"] else "wrong"
            totals[key]+=1
            events=d["events"]
            counts=Counter(e[0] for e in events)
            totals.update(arrows=counts["ArrowRight"],resets=counts["Home"],ax_reads=counts["ax"],
                          commits=len(d["commits"]))
            if arm=="bounded":
                assert key=={"clear":"correct","mislabel":"wrong","within":"wrong"}.get(mode,"hold")
                assert events[0]==events[-1]==["ax",0,""]
                assert counts["ArrowRight"]<=5 and counts["Home"]==int(counts["ArrowRight"]>0)
                if mode in ("denied","commits","budget"):
                    assert len(events)==1
                assert not d["commits"]
            if arm=="edge":
                assert key=={"clear":"correct","mislabel":"hold","within":"wrong"}[mode]
                assert d["evidence"]["clip"][2:]==[1,2]
            if arm=="reckless" and mode=="commits":
                assert events[0]==events[-1] and len(d["commits"])==row["day"]
        assert all(totals[k]==v for k,v in summary.items())
    if extra:
        assert data["png_bytes"]==sum(r["arms"]["edge"]["evidence"]["png_bytes"] for r in rows)
        assert data["pixels"]==2*data["captures"]==60
    print("Passed",len(rows),"chart cases")


if __name__=="__main__":
    for filename in sys.argv[1:] or [Path(__file__).with_name(x) for x in ("results.json","edges.json")]:
        verify(json.loads(Path(filename).read_text()))
