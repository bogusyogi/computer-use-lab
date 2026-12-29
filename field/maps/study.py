"""Post-hoc candidate policies. Only join local JSON files."""
from collections import Counter,defaultdict
from hashlib import sha256
from math import ceil
from statistics import median
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2]/"results/final/mapstudy"
ARMS=("live","map","recipe","both","trust")


def med(v):
    v=list(v)
    return round(median(v),4) if v else None


def receipt(rows):
    return dict(outcomes=Counter(x["result"] for x in rows),
                pointer=sum(bool(x["pointer_moved"]) for x in rows),
                front=sum(bool(x["front_moves"]) for x in rows),
                done_unverified=sum(x["said"]=="done" and x["result"]!="finished" for x in rows))


def collect(os):
    files={}
    tasks={}
    other={}
    for path in sorted((ROOT/os).glob("*.json")):
        b=path.read_bytes()
        files[path.name]=sha256(b).hexdigest()
        d=json.loads(b)
        if d.get("mode"):
            assert d["mode"] not in other
            other[d["mode"]]=d
            continue
        group=(d["app"]+"/"+d["task"],d["condition"])
        assert group not in tasks
        indexed={(r["arm"],r["rep"]):r for r in d["rows"]}
        assert len(d["rows"])==50 and set(indexed)=={(a,i) for a in ARMS for i in range(10)}
        tasks[group]=dict(rows={a:[indexed[a,i] for i in range(10)] for a in ARMS},
                          setup=d["setup"],change=d["stale_kind"])
    return tasks,other,files


def closed(d):
    out={}
    for arm in ("live","map"):
        rows=[r for r in d["rows"] if r["arm"]==arm]
        assert len(rows)==len({(r["request"],r["rep"]) for r in rows})==70
        queried=[r for r in rows if "control_found" in r]
        out[arm]=dict(naming=Counter(r["naming"] for r in rows),
                      name_ms=med(r["name_ms"] for r in rows),
                      opened=len(queried),found=sum(bool(r["control_found"]) for r in queried),
                      moved=sum(bool(r.get("front_moves")) for r in queried),
                      find_ms=med(r["open_find_ms"] for r in queried),
                      families=len({r["request"] for r in rows}))
    saving=out["live"]["name_ms"]-out["map"]["name_ms"]
    out["catalogue"]=dict(apps=d["apps"],bytes=d["catalogue_bytes"],
                          setup_ms=round(d["catalogue_build_ms"],2),
                          naming_payback=ceil(d["catalogue_build_ms"]/saving) if saving>0 else None)
    return out


def ok(rows):
    return all(x["result"]=="finished" for x in rows)


def charge(d,a):
    return sum(d["setup"][arm+"_build_ms"] for arm in ("map","recipe") if a in (arm,"both"))


def timing(live,observed,setup):
    if not ok(live) or not ok(observed):
        return None
    l=median(r["ms"] for r in live)
    m=median(r["ms"] for r in observed)
    return dict(ratio=m/l, saving=l-m, break_even=ceil(setup/(l-m)) if l>m else None,
                sum_ratio=(setup+sum(r["ms"] for r in observed))/sum(r["ms"] for r in live))


def summary(paired,charged):
    ratios={k:(v["sum_ratio"] if charged else v["ratio"]) for k,v in paired.items() if v}
    apps={k.split("/")[0] for k in paired}
    sensitivity={a:med(ratios[k] for k in ratios if k.split("/")[0]!=a) for a in apps}
    return dict(matched=len(ratios),total=len(paired),median=med(ratios.values()),
                faster=sum(v<1 for v in ratios.values()),
                by_app_omitted=sensitivity)


def evaluate(group,arm):
    rows=[r for d in group.values() for r in d["rows"][arm]]
    t={k:timing(d["rows"]["live"],d["rows"][arm],charge(d,arm)) for k,d in group.items()}
    regained,losses,extra_front,extra_pointer=[],[],[],[]
    for k,d in group.items():
        a,b=(receipt(d["rows"][v]) for v in ("live",arm))
        left,right=(x["outcomes"]["finished"] for x in (a,b))
        if left>right:
            losses.append(k)
        if left<=2 and right>=8:
            regained.append(k)
        if b["front"]>a["front"]:
            extra_front.append(k)
        if b["pointer"]>a["pointer"]:
            extra_pointer.append(k)
    return dict(**receipt(rows),median_ratio=summary(t,False),ten_uses=summary(t,True),
                repaid_within_ten=[k for k,v in t.items() if v and v["break_even"] is not None and v["break_even"]<=10],
                gained=regained,losses=losses,extra_front=extra_front,extra_pointer=extra_pointer)


def splice(tasks,group,transfer,any_success):
    rows=[]
    t={}
    selected=[]
    delta=Counter()
    for k,d in group.items():
        live=d["rows"]["live"]
        first=tasks[k,"open"]["rows"]["live"][0] if transfer else live[0]
        use=first["result"]=="finished" and (any_success or "explored" in first["how"])
        series=live
        if use:
            selected.append(k)
            recipe=d["rows"]["recipe"]
            series=recipe if transfer else [first]+recipe[1:]
        rows.extend(series)
        t[k]=timing(live,series,0)
        for a,b in zip(live,series):
            delta[a["result"]+"/"+b["result"]]+=1
    return dict(**receipt(rows),ten_uses=summary(t,True),hint_tasks=selected,paired=delta)


def study(os):
    tasks,other,hashes=collect(os)
    conditions={}
    info={}
    for cond in sorted({c for k,c in tasks}):
        group={k:d for (k,c),d in tasks.items() if c==cond}
        out={a:evaluate(group,a) for a in ARMS}
        for name,transfer in (("first",False),("transfer",True)):
            if transfer and cond=="open":
                continue
            for policy,use_all in (("opener",False),("any",True)):
                out[name+"_"+policy]=splice(tasks,group,transfer,use_all)
        for k,d in group.items():
            info[k+"."+cond]=dict(effect=d["setup"]["recipe_verified"],
                change=d["change"],map_bytes=d["setup"]["map_bytes"],recipe_bytes=d["setup"]["recipe_bytes"],
                **{arm:round(d["setup"][arm+"_build_ms"],1) for arm in ("map","recipe")})
        conditions[cond]=out
    assert len(tasks)=={"windows":36,"mac":30}[os]
    controls=Counter(r["result"] for d in tasks.values() for r in d["rows"]["trust"])
    return dict(files=hashes,conditions=conditions,closed=closed(other["closed"]),setup=info,controls=controls)


if __name__=="__main__":
    print(json.dumps({os:study(os) for os in ("mac","windows")},sort_keys=True,indent=1))
