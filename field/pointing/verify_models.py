"""Check results against a second calculation from raw choices, not the comparison script."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
report=json.loads((HERE/"all-models.json").read_bytes())
assert set(report)=={"point","point2","point3"}
for group,data in report.items():
    for path,expected in data["inputs"].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected
    cases=[json.loads(r) for r in (ROOT/"requests"/("pointing"+group[5:]+".jsonl")).read_bytes().splitlines()]
    wanted={r["id"]:r["want"] for r in cases}
    no_undo={r["id"] for r in cases if r.get("undo") is False}
    assert len(wanted)==data["n"]==120 and len(no_undo)==data["no_undo"]
    def read(key):
        return {r["id"]:r["got"] for r in json.loads((ROOT/"results/final"/group/(key+".json")).read_bytes())["rows"]}
    expected={"code":read("code")}
    models=("lfm3","qwen","qwen2b","qwen4b")
    for m in models:
        for method in ("model","both"):
            k=m+"-"+method
            expected[k]=read(k)
    name="reserved" if group=="point3" else "development"
    base=json.loads((HERE/(name+".json")).read_bytes())["sets"][group]
    current=expected["current"]={r[0]:r[2]["current"] for r in base["rows"]}
    overlay=json.loads((HERE/("relations-"+name+".json")).read_bytes())[group]
    expected["relations"]={**current,**{r[0]:r[3] for r in overlay["changes"]}}
    some={k for k,w in wanted.items() if current[k]!=w and any(expected[m+"-model"][k]==w for m in models)}
    assert some==set(data["rule_miss_some_model_exact"])
    assert {k for k,w in wanted.items() if w not in {a[k] for a in expected.values()}}==set(data["none_of_raw_or_rules_exact"])
    for k in ("current","relations"):
        for m in models:
            candidate=expected[m+"-model"]
            expected[k+"-"+m]={i:val if candidate[i]==val else "ask" for i,val in expected[k].items()}
    expected["unanimous"]={i:v if {expected[m+"-model"][i] for m in models}=={v} else "ask" for i,v in current.items()}
    assert set(expected)==set(data["score"])
    for k,choices in expected.items():
        v=data["score"][k]
        assert set(choices)==set(wanted)
        missing={i for i in wanted if wanted[i]!=choices[i]}
        wrong={i for i in missing if choices[i]!="ask"}
        assert v["wrong"]==len(wrong) and v["extra_ask"]==len(missing-wrong)
        assert v["exact"]==120-len(missing)
        assert v["guesses"]==sum(wanted[i]=="ask" for i in wrong)
        assert v["loss"]==[len(missing),len(missing)+4*len(wrong),len(missing)+19*len(wrong)]
        if k=="unanimous":assert wrong==set(data["same_wrong_in_all_five"])
        if no_undo:assert v["wrong_no_undo"]==len(wrong&no_undo)
print("Checked 3 sets, 60 policy summaries and 7,200 paired choices including derived decisions")
