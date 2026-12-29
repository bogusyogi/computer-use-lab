"""Retrospective comparison of aligned public predictions. No inference, scorer or driver."""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MODELS=("qwen","lfm3","qwen2b","qwen4b")


def compare(name):
    stage="reserved" if name=="point3" else "development"
    inputs={}
    def source(p):
        data=p.read_bytes()
        inputs[p.relative_to(ROOT).as_posix()]=hashlib.sha256(data).hexdigest()
        return data
    cases=[json.loads(line) for line in source(ROOT/"requests"/("pointing"+name[5:]+".jsonl")).splitlines()]
    ids=[r["id"] for r in cases]
    assert len(cases)==len(set(ids))==120
    truth=[r["want"] for r in cases]
    screens=[{o["n"] for o in r["screen"]} for r in cases]
    fixed=json.loads(source(HERE/(stage+".json")))["sets"][name]
    overlay=json.loads(source(HERE/("relations-"+stage+".json")))[name]
    folder=ROOT/"results/final"/name
    policies={}
    for key in ["code"]+[f"{m}-{part}" for m in MODELS for part in ("model","both")]:
        raw=json.loads(source(folder/(key+".json")))["rows"]
        byid={r["id"]:r for r in raw}
        assert len(raw)==len(byid)==len(ids) and set(byid)==set(ids)
        assert all((r["said"],r["want"])==(byid[r["id"]]["said"],byid[r["id"]]["want"]) for r in cases)
        policies[key]=[byid[i]["got"] for i in ids]
    assert [(r[0],r[1]) for r in fixed["rows"]]==list(zip(ids,truth))
    for key in ("code","qwen4b-model","qwen4b-both"):
        assert policies[key]==[r[2][key] for r in fixed["rows"]]
    policies["current"]=[r[2]["current"] for r in fixed["rows"]]
    policies["relations"]=policies["current"].copy()
    for uid,_,base,change in overlay["changes"]:
        i=ids.index(uid)
        assert base==policies["current"][i]
        policies["relations"][i]=change
    standalone=[policies[m+"-model"] for m in MODELS]
    for label,pred in zip(MODELS,standalone,strict=True):
        for family in ("current","relations"):
            policies[family+"-"+label]=[p if p==q else "ask" for p,q in zip(policies[family],pred,strict=True)]
    policies["unanimous"]=[p if all(arm[i]==p for arm in standalone) else "ask"
                             for i,p in enumerate(policies["current"])]
    no_undo={i for i,r in enumerate(cases) if r.get("undo") is False}
    def metrics(answers):
        bad=set()
        exact=extra=guess=invalid=need=0
        for i,(out,want) in enumerate(zip(answers,truth,strict=True)):
            if out!="ask" and (type(out) is not int or out not in screens[i]):
                invalid+=1
                bad.add(i)
            elif out==want:
                exact+=1
                need+=int(want=="ask")
            elif out=="ask":extra+=1
            else:
                bad.add(i)
                guess+=int(want=="ask")
        wrong=len(bad)
        assert exact+wrong+extra==len(ids)
        return dict(exact=exact,needed_ask=need,extra_ask=extra,wrong=wrong,guesses=guess,
                    wrong_target=wrong-guess-invalid,invalid=invalid,wrong_no_undo=len(bad&no_undo) if no_undo else None,
                    loss=[extra+price*wrong for price in (1,5,20)]),bad
    reference,errors=metrics(policies["current"])
    scores={}
    for name2,pred in policies.items():
        tally,bad=metrics(pred)
        gain=reference["wrong"]-tally["wrong"]
        asks=tally["extra_ask"]-reference["extra_ask"]
        tally.update(shared_error=len(errors&bad),new_wrong=[ids[i] for i in sorted(bad-errors)],
                     avoided_wrong=[ids[i] for i in sorted(errors-bad)],
                     break_even=round(asks/gain,4) if gain>0 and asks>0 else None)
        scores[name2]=tally
    assert all(scores["relations"][k]==v for k,v in overlay["scores"]["relations"].items() if k in scores["relations"])
    exact_among_models=[ids[i] for i in range(len(ids)) if policies["current"][i]!=truth[i] and
                         any(arm[i]==truth[i] for arm in standalone)]
    shared=[ids[i] for i in sorted(errors) if all(arm[i]==policies["current"][i] for arm in standalone)]
    no_correct=[ids[i] for i,w in enumerate(truth) if all(arr[i]!=w for k,arr in policies.items()
                                                     if k in ("code","current","relations") or k.endswith(("-model","-both")))]
    return dict(n=len(ids),no_undo=len(no_undo),inputs=inputs,score=scores,
                same_wrong_in_all_five=shared,rule_miss_some_model_exact=exact_among_models,
                none_of_raw_or_rules_exact=no_correct)


if __name__=="__main__":
    print(json.dumps({name:compare(name) for name in ("point","point2","point3")},indent=1))
