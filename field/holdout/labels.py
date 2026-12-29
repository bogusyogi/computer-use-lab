"""Reconstruct target sets in SQLite from the previous author's labels. Caller-free and generator-free."""
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from itertools import combinations

HERE=Path(__file__).resolve().parent
SRC=HERE.parents[1]/"requests/train/clues-new.tsv"
WORDS="first second third fourth fifth sixth seventh eighth".split()


def rows(stem):
    return [json.loads(s) for p in sorted(HERE.glob(stem+"-*.jsonl")) for s in p.read_text().splitlines()]


def screen(db,t):
    db.execute("delete from cards")
    for node in t["screen"]:
        db.execute("insert into cards values(:n,:kind,:text,:colour,:x,:y,:w,:h)",node)
        assert 0<=node["x"] and 0<=node["y"] and node["x"]+node["w"]<=1200 and node["y"]+node["h"]<=800
    assert not db.execute("""select 1 from cards a join cards b on a.id<b.id
        where a.x<b.x+b.w and b.x<a.x+a.w and a.y<b.y+b.h and b.y<a.y+a.h""").fetchone()


def solve(db,t,label):
    shape,log,text,program=label
    size,kind=shape.split()
    assert t["said"]==text
    assert db.execute("select count(*) from cards where kind=?",(kind,)).fetchone()[0]==len(t["screen"])==int(size)
    history=[int(element.split()[-1]) for element in log.split("; ") if element.startswith("click ")]
    assert history==[e["n"] for e in t["before"] if e["did"]=="click"]
    facts=json.loads(program)
    clause,=[x for x in facts if x[0]!="kind"]
    assert all(x[1]==kind for x in facts if x[0]=="kind")
    family,*spec=clause
    def values(query,params=()):
        return sorted(r[0] for r in db.execute("select id from cards "+query,params))
    if family=="count":
        direction={"left":"x","right":"x desc","top":"y","bottom":"y desc","start":"id","end":"id desc"}[spec[1]]
        result=values("order by "+direction+" limit 1 offset ?",(spec[0]-1,))
    elif family=="where":
        assert spec[1]=="it"
        axis,sign={"before":("id",-1),"after":("id",1),"above":("y",-1),"below":("y",1),
                   "left_of":("x",-1),"right_of":("x",1),"next_to":("x",0)}[spec[0]]
        anchor=db.execute("select "+axis+" from cards where id=?",(history[-1],)).fetchone()[0]
        side={-1:"<",1:">",0:"<>"}[sign]
        result=values(f"where {axis}{side}? order by abs({axis}-?) limit 1",(anchor,anchor))
    elif family=="clicked":
        previous={"first_click":history[0],"last_click":history[-1]}
        if len(history)>1:previous["click_before_last"]=history[-2]
        result=values("where id=?",(previous[spec[0]],))
    elif family=="other":
        result=values("where id<>?",(history[-1],))
    elif family in ("down","across"):
        axis="x" if family=="across" else "y"
        if spec[0]=="middle":
            assert int(size)%2
            result=values(f"order by {axis} limit 1 offset (select count(*)/2 from cards)")
        else:
            fn="max" if spec[0] in ("right","bottom") else "min"
            result=values(f"where {axis}=(select {fn}({axis}) from cards)")
    elif family=="size":
        expr={"widest":"w","tallest":"h","smallest":"w*h","biggest":"w*h"}[spec[0]]
        fn="min" if spec[0]=="smallest" else "max"
        result=values(f"where {expr}=(select {fn}({expr}) from cards)")
    elif family=="about":
        result=values("where title=?",(spec[0],))
    elif family=="colour":result=values("where color=?",(spec[0],))
    elif family=="unsure":result=values("")
    else:raise AssertionError(clause)
    return result


def check():
    inputs=rows("tasks")
    labels=rows("answers")
    assert len(inputs)==len(labels)==len({r["id"] for r in labels})
    assert not any(set(task)!={"id","screen","before","said","undo"} for task in inputs)
    # Only an author ID is used to join the clue source, never the proposed answer.
    raw={entry[0]:entry[1:] for entry in csv.reader(SRC.read_text().splitlines(),delimiter="\t",quoting=csv.QUOTE_NONE)}
    db=sqlite3.connect(":memory:")
    db.execute("create table cards(id integer primary key,kind text,title text,color text,x int,y int,w int,h int)")
    found={}
    groups=defaultdict(list)
    for task,entry in zip(inputs,labels,strict=True):
        assert task["id"]==entry["id"]
        screen(db,task)
        found[task["id"]]=solve(db,task,raw[entry["source"]])
        groups[entry["source"]].append(task)
    db.close()
    for gold in labels:
        matches=found[gold["id"]]
        assert matches and matches==gold["eligible"],(gold["id"],matches)
        assert gold["first"]==(matches[0] if len(matches)==1 else "ask")
        # The user's second utterance discloses the intended target.
        second=WORDS.index(gold["reply"].split()[2])+1
        assert second in matches and second==gold["target"]
    pairs=0
    for group in groups.values():
        assert len(group) in (1,2)
        if len(group)==2:
            a,b=group
            assert a["said"]==b["said"] and a["before"]==b["before"]
            assert sum(x!=y for x,y in zip(a["screen"],b["screen"],strict=True))==1
            assert sorted([len(found[a["id"]]),len(found[b["id"]])])==[1,2]
            pairs+=1
    print(json.dumps(dict(source_sha256=sha256(SRC.read_bytes()).hexdigest(),
          labels=len(found),independent_sql_matches=len(labels),contrasts=pairs,
          ambiguity=sum(len(x)>1 for x in found.values())),indent=2))


if __name__=="__main__":check()
