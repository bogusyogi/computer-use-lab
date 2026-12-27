"""Offline checks for a completed run. Requires only the Python standard library."""
import json
import sys
from collections import Counter
from pathlib import Path


def check_motion(data):
    trials=data["trials"]
    assert [r["seed"] for r in trials] == list(range(930211,930219))
    for r in trials:
        x,y,n,h=r["target"]
        assert r["mutations"] == 0
        for arm,result in r["results"].items():
            assert result["answer"] in ("red","blue")
            assert (result["answer"] == r["truth"]) == (arm != "moving")
            if arm == "moving":
                assert [clip[:4] for clip in result["clips"]] == [[x,y+n//5,n,3*n//5],[x,y,n,n//5]]
    for arm,s in data["summary"].items():
        assert s["wrong"] == (8 if arm=="moving" else 0)
        clips = [c for r in trials for c in r["results"][arm]["clips"]]
        assert s["calls"] == len(clips)
        assert s["pixels"] == sum(w*h for _,_,w,h,_ in clips)
        assert s["bytes"] == sum(c[4] for c in clips)
    print("Passed 8 motion counterexamples and controls")


def check(data):
    if data["seed"] == 930211:
        return check_motion(data)
    trials = data["trials"]
    families = {730211: ("ax","dom","tiles","cover","bands","tie","knife"), 830211: ("stripes",)}[data["seed"]]
    assert len(trials) == 16 * len(families)
    assert Counter(r["family"] for r in trials) == {f: 16 for f in families}
    pairs = {}
    for r in trials:
        pairs.setdefault((r["family"],r["seed"]),[]).append(r)
        x,y,n,h = r["target"]
        assert n == h and n in [100,150,200]
        red,blue = r["area"]["red"],r["area"]["blue"]
        assert red+blue == n*n
        assert r["truth"] == (None if red==blue else "red" if red>blue else "blue")
        for arm,result in r["results"].items():
            clips = result["clips"]
            if arm in ("ax","declared"):
                assert clips == []
            elif arm == "viewport":
                assert len(clips) == 1 and clips[0][:4] == [0,0,*data["viewport"]]
            else:
                rows = set()
                for left,top,w,height,length in clips:
                    assert x <= left < left+w <= x+n and y <= top < top+height <= y+n
                    assert length > 0 and rows.isdisjoint(range(top,top+height))
                    rows.update(range(top,top+height))
            if arm == "certified":
                assert len(clips) <= 3
                if result["answer"]:
                    assert sum(c[2]*c[3] for c in clips) > n*n//2
                else:
                    assert len(rows) == n
            if arm in ("target","viewport","certified"):
                assert result["answer"] == r["truth"]
    for (family,_),pair in pairs.items():
        assert sorted(r["twin"] for r in pair) == [0,1]
        p,q = pair
        assert p["target"] == q["target"]
        assert (p["truth"] != q["truth"]) == (family != "tie")
        if family not in ("ax","dom"):
            for arm in ("ax","declared"):
                assert p["results"][arm] == q["results"][arm]
        if family == "bands":
            assert p["results"]["fixed"]["answer"] == q["results"]["fixed"]["answer"]
    for arm,s in data["summary"].items():
        total = Counter()
        for r in trials:
            result = r["results"][arm]
            pred,truth = result["answer"],r["truth"]
            if pred is None:
                total["correct_hold" if truth is None else "abstain"] += 1
            else:
                total["correct" if pred==truth else "wrong"] += 1
            for _,_,w,h,length in result["clips"]:
                total.update(calls=1,pixels=w*h,bytes=length)
        assert all(s[k]==total[k] for k in ("correct","correct_hold","abstain","wrong","calls","pixels","bytes"))
        assert s["n"] == len(trials)
    print(f"Passed {len(trials)} trials, {len(pairs)} pairs, {len(data['summary'])} arms")


if __name__ == "__main__":
    for name in sys.argv[1:] or [Path(__file__).with_name(x) for x in ("results.json","stripes.json","motion.json")]:
        check(json.loads(Path(name).read_text()))
