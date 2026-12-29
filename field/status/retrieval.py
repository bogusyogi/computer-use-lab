"""Study status proposals only. Never emit a service operation."""
from collections import Counter
import csv
from functools import lru_cache
from hashlib import file_digest
import json
import math
import mmap
from pathlib import Path
import re
import sys

from score import HERE, ROOT, prepare, requested, offline

PIN="ee21d840774c8cdc31ac46695f51fd5052432c1605baa965c8077712b8d75068"


def words(s):
    return tuple(re.findall("[a-z0-9]+",s.casefold()))


def normalized(seq):
    n=math.sqrt(math.fsum(x*x for x in seq.values()))
    return {k:v/n for k,v in seq.items()} if n else {}


def read_embeddings(path,queries):
    wanted={w for text in queries for w in words(text)}
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest()!=PIN:
            raise ValueError("unexpected embedding revision")
    with path.open("rb") as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        start=buf.find(b'"vectors":{')
        assert start>0
        pattern=re.compile(rb'"([a-z0-9]+)":(\[[^\]]+\])')
        vec={m[1].decode():normalized(dict(enumerate(json.loads(m[2])[:100])))
             for m in pattern.finditer(buf,start) if m[1].decode() in wanted}
    assert all(len(v)==100 for v in vec.values())
    return vec,dict(known=len(vec),required=len(wanted),sha256=PIN)


def sources():
    a,b=([("read" if r[0]=="status" or i==58 else "other",r[3]) for i,r in enumerate(prepare(split),1)]
         for split in ("A","B"))
    assert sum(k=="read" for k,s in a+b)==26
    challenge=[(k,s) for k,t,s in csv.reader((HERE/"queries.tsv").read_text().splitlines(),delimiter="\t")]
    external=[]
    dev=ROOT/"requests/dev.tsv"
    external.extend(line.split("\t")[2] for line in dev.read_text().splitlines())
    for n in ("","2","3"):
        p=ROOT/"requests"/("pointing"+n+".jsonl")
        external.extend(json.loads(line)["said"] for line in p.read_text().splitlines())
    p=ROOT/"requests/train/clues-new.tsv"
    with p.open() as handle:
        external.extend(r[3] for r in csv.reader(handle,delimiter="\t",quoting=csv.QUOTE_NONE))
    assert len(external)==897 and len(challenge)==96
    return a,b,challenge,[("external",s) for s in external]


def study(path):
    a,b,challenge,other=sources()
    groups=(a+b,challenge,other)
    texts={s for data in groups for _,s in data}
    vec,info=read_embeddings(path,texts)
    base={words(s) for _,s in a+b}
    seen={words(s) for _,s in other}
    joint=challenge+other
    meta=dict(external_unique=len(seen),external_vs_prototypes=len(seen & base),
              external_vs_challenge=len(seen & {words(s) for _,s in challenge}),
              challenge_vs_prototypes=len(base & {words(s) for _,s in challenge}))

    @lru_cache(None)
    def encode(kind,text):
        tokens=words(text)
        if kind=="word":
            return normalized(Counter(tokens))
        if kind=="char":
            string=" "+" ".join(tokens)+" "
            return normalized(Counter(string[i:i+3] for i in range(len(string)-2)))
        total=Counter()
        for token in tokens:
            total.update(vec.get(token,{}))
        return normalized(total)

    def margin(kind,text,protos):
        left=encode(kind,text)
        maxima={"read":-2.0,"other":-2.0}
        for tag,s in protos:
            right=encode(kind,s)
            similarity=math.fsum(value*right.get(i,0) for i,value in left.items())
            maxima[tag]=max(maxima[tag],similarity)
        return maxima["read"]-maxima["other"]

    rules={i for i,(_,q) in enumerate(joint) if requested(q)}
    assert sum(i<96 for i in rules)==26

    def marks(indices):
        selected=rules|indices
        reads={i for i,(k,_) in enumerate(joint) if k=="read"}
        wrong=selected-reads
        return dict(right=len(reads & selected),recovered=sorted(i+1 for i in (indices-rules)&reads),
                    missed=len(reads-selected),near_false=sorted(i+1 for i in wrong if i<96),
                    external_false=sorted(i-96+1 for i in wrong if i>=96))

    results={"rule":marks(set())}
    cuts={}
    agreements=[]
    for kind in ("word","char","vector"):
        negatives=[margin(kind,q,train) for train,dev in ((a,b),(b,a))
                   for k,q in dev if k!="read"]
        cutoff=max(0.0,max(negatives))
        cuts[kind]=round(cutoff,8)
        scores={i:margin(kind,q,a+b) for i,(_,q) in enumerate(joint) if i not in rules}
        for label,t in (("positive",0.0),("calibrated",cutoff)):
            selected={i for i,s in scores.items() if s>t}
            results[kind+"_"+label]=marks(selected)
            if label=="calibrated":
                agreements.append(selected)
    results["unanimous"]=marks(set.intersection(*agreements))
    return dict(vectors=info,overlap=meta,calibration=cuts,results=results)


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps(study(Path(sys.argv[1])),indent=1,sort_keys=True))
