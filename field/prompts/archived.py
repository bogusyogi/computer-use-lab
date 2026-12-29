"""Reclassify the observed two-file state. No inference about hidden prompts."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2]


def compare():
    data={}
    for p in sorted((ROOT/"results/final/desktop").glob("*-save.json")):
        d=json.loads(p.read_bytes())
        cases=[r for r in d["rows"] if r["case"]=="save"]
        n={"macos":4,"windows":20}[d["os"]]
        arm=d["os"]+"."+d["arm"]
        assert len(cases)==4*n and arm not in data
        assert len({(v["variant"],v["rep"]) for v in cases})==4*n
        stats=Counter()
        by_variant={}
        for r in cases:
            a,b=r["log"]
            conflict=r["variant"].startswith("changed_")
            assert a in ("a=one","a=draft a","a=outside") and b in ("b=two","b=draft b")
            if b!="b=two":
                result="wrong_document"
            elif a=="a=draft a":
                result="overwrote_outside_change" if conflict else "saved"
            else:
                assert a==("a=outside" if conflict else "a=one")
                result="nothing"
            assert r["result"]==result and not r["note"]
            delivery=r["said"].split()[0]
            assert delivery in ("Done","Err")
            by_variant.setdefault(r["variant"],Counter())[delivery+"/"+result]+=1
            stats[result]+=1
            if delivery=="Done" and result!="saved":
                stats["dispatch_done_without_intended_save"]+=1
        data[arm]=dict(n=len(cases),by_variant=by_variant,outcomes=stats,
                       file=str(p.relative_to(ROOT)),sha256=sha256(p.read_bytes()).hexdigest())
    assert len(data)==9 and sum(v["n"] for v in data.values())==464
    return data


def editor():
    rows=[]
    for name in ("bound","late-after","save-after"):
        for line in (ROOT/"field"/(name+".jsonl")).read_text().splitlines():
            d=json.loads(line)
            rows.append({k:d.get(k) for k in ("case","archive","actual","save","disk_notes","live_notes")})
    return rows


if __name__=="__main__":
    print(json.dumps(dict(desktop=compare(),editor=editor()),indent=1,sort_keys=True))
