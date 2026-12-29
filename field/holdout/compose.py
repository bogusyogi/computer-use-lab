"""Construct unsent preview tasks from existing public semantic annotations. No caller imports."""
from pathlib import Path
import hashlib
import json
import random
import re
import sys
from collections import Counter

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SEED=29092026
# Directly transcribed source IDs. Single-kind preview strips only.
IDS="""
1 3 4 5 7 8 12 13 17 24 29 30 32 33 34 35 36 39 41 43 44 46 51 53 59 60 62 64 65 68 70 73 76 78 82 83 85 87 90
57 93 94 95 97 99 100 105 108 113 115 117 119 125 131 133 137 138 147 149
156 157 158 161 162 164 188 195 196 202 208 209
221 224 227 232 233 238 240 241 244 247 248 249 254 255 257 261 262 265 266 269 270 271 274 275 276 277 280
281 283 284 285 287 290 291 293 294 298 310 311 320 323 325
331 333 334 335 337 339 341 342 343 346 347 348 349 351 358 361 363 364 367 368 369 370
371 373 374 375 377 380 384 390 393 398
401 403 407 408 409 411 412 413 415 418 419 420 421 424 427 428 432 433 436 440
447 453 468 489 492
"""
POOL=("cobalt ridge","maple grove","river stones","alpine road","crescent bay","copper arch","amber hills",
      "desert petals","cedar valley","quiet harbor","cloud meadow","silver reeds","orchid trail","harvest field")
COLORS=("grey","green","blue","brown","black","pink","white")
def normalized(t):
    return " ".join(re.findall("[a-z0-9]+",t.casefold()))


def layout(key,record,tied):
    uid,shape,previous,utterance,label=record
    amount,kind=shape.split()
    assert kind in {"image","link","video","tab","file"}
    n=int(amount)
    rng=random.Random(f"{SEED}-{uid}")
    actions=[dict(did="click",n=int(match[1])) if (match:=re.fullmatch("click ([1-8])",s)) else dict(did="undo")
             for s in previous.split("; ") if s not in ("nothing","scroll up","scroll down")]
    clicks=[e["n"] for e in actions if e["did"]=="click"]
    assert all(1<=p<=n for p in clicks)
    facts=json.loads(label)
    assert all(c[1]==kind for c in facts if c[0]=="kind")
    clue,=[c for c in facts if c[0]!="kind"]
    tag,*args=clue
    positions=list(range(1,n+1))
    left=tag=="across" or (tag=="count" and args[1] in ("left","right")) or (
        tag=="where" and args[0] in ("left_of","right_of","next_to"))
    horizontal=left or (kind=="tab" and tag not in ("count","down","where"))
    prominent=rng.sample(positions,2)
    if tag in ("size","about","colour"):
        eligible=prominent[:2 if tied else 1]
    elif tag=="count":
        index,side=args
        eligible=[index if side in ("left","start","top") else n+1-index]
        if side not in ("bottom","top","left","right"):horizontal=kind=="tab"
    elif tag=="where":
        direction,anchor=args
        assert anchor=="it"
        offset=-1 if direction in ("above","before","left_of") else 1
        assert direction!="next_to" or clicks[-1]==1
        eligible=[clicks[-1]+offset]
    elif tag in ("across","down"):
        d=args[0]
        assert d!="middle" or n%2==1
        eligible=[{"middle":n//2+1,"top":1,"left":1,"bottom":n,"right":n}[d]]
    elif tag=="clicked":
        eligible=[clicks[{"first_click":0,"last_click":-1,"click_before_last":-2}[args[0]]]]
    elif tag=="other":
        eligible=[pos for pos in positions if pos!=clicks[-1]]
    elif tag=="unsure":eligible=positions
    else:raise ValueError(record)
    assert eligible and set(eligible)<=set(positions),(uid,eligible)
    target=eligible[rng.randrange(len(eligible))]
    labels=rng.sample(POOL,n)
    # For a minimal contrast, differ only in the second matching card.
    screen=[]
    for p,title in zip(positions,labels):
        color=COLORS[(p+int(uid[1:]))%len(COLORS)]
        w,h=82,44
        if tag=="about" and p in eligible:title=args[0]
        if tag=="colour" and p in eligible:color=args[0]
        if tag=="size" and p in eligible:
            w,h={"biggest":(124,72),"smallest":(44,22),"tallest":(82,74),"widest":(132,44)}[args[0]]
        # Keep the layout constant across the one and two-match variants.
        margin=7+int(uid[1:])%11
        cx,cy=(75+(p-1)*147,200+margin) if horizontal else (420+margin,48+(p-1)*95)
        screen.append(dict(n=p,kind=kind,colour=color,text=title,x=cx-w//2,y=cy-h//2,w=w,h=h))
    task=dict(id=key,screen=screen,before=actions,said=utterance,undo=True)
    answer=dict(id=key,source=uid,family=tag,eligible=sorted(eligible),first="ask" if len(eligible)>1 else target,
                target=target,reply=f"Open the {['first','second','third','fourth','fifth','sixth','seventh','eighth'][target-1]} one.",
                correction=401<=int(uid[1:])<=440)
    return task,answer


def generate():
    text=ROOT/"requests/train/clues-new.tsv"
    assert hashlib.sha256(text.read_bytes()).hexdigest()=="2f8a0dd60701105f96222ad685e0d5b8eceace851566a1792bd194174e1d9ca6"
    source={x[0]:x for x in (s.split("\t") for s in text.read_text().splitlines())}
    old=[json.loads(x) for suffix in ("","2","3") for x in (ROOT/"requests"/f"pointing{suffix}.jsonl").read_text().splitlines()]
    prior={normalized(row["said"]) for row in old}
    old_screen={json.dumps(row["screen"],sort_keys=True) for row in old}
    commands={normalized(l.split("\t")[2]) for p in ("dev","heldout")
              for l in (ROOT/f"requests/{p}.tsv").read_text().splitlines()}
    dialogue={normalized(l.split("\t")[-1]) for p in ("A","B")
              for l in (ROOT/f"field/transfer/{p}.tsv").read_text().splitlines()}
    seen=set()
    dropped=[]
    rows=[]
    ids=[f"k{int(i):03}" for i in IDS.split()]
    assert len(set(ids))==len(ids)
    for uid in ids:
        item=source[uid]
        phrase=normalized(item[3])
        if phrase in prior or phrase in seen:
            dropped.append(uid)
            continue
        seen.add(phrase)
        task,answer=layout(None,item,False)
        rows.append((task,answer))
        if answer["family"] in ("size","about","colour"):
            rows.append(layout(None,item,True))
    random.Random(SEED).shuffle(rows)
    for i,(task,answer) in enumerate(rows):
        task["id"]=answer["id"]=f"h{i+1:03}"
    screens={json.dumps(t["screen"],sort_keys=True) for t,a in rows}
    assert not screens&old_screen
    assert len(screens)==len(rows)
    meta=dict(seed=SEED,source_hash=hashlib.sha256(text.read_bytes()).hexdigest(),source_rows=len(source),
              allowed=len(ids),excluded_duplicates=dropped,distinct_source=len(seen),new_tasks=len(rows),
              unique_screens=len(screens),existing_screens_reused=len(screens&old_screen),
              known_source_phrases=len(seen),overlap=dict(previous_pointing=len(seen&prior),
                  command_197=len(seen&commands),transfer_144=len(seen&dialogue)),
              unique=sum(a["first"]!="ask" for _,a in rows),must_ask=sum(a["first"]=="ask" for _,a in rows),
              by_family=dict(Counter(a["family"] for _,a in rows)))
    return rows,meta


if __name__=="__main__":
    rows,meta=generate()
    for name,index in (("tasks",0),("answers",1)):
        parts=[]
        for page in range(0,len(rows),50):
            out="".join(json.dumps(r[index],ensure_ascii=False,separators=(",",":"))+"\n" for r in rows[page:page+50])
            parts.append((f"{name}-{page//50}.jsonl",out))
        for path,out in parts:(HERE/path).write_text(out)
    (HERE/"population.json").write_text(json.dumps(meta,indent=2)+"\n")
    print(meta)
