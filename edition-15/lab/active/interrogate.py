"""Active AX observations against synthetic keyboard-accessible canvas charts."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import platform
import random
import re
import sys

from playwright.sync_api import sync_playwright

SEED = 27042
FAMILIES = ("clear", "silent", "stale", "ambiguous", "denied", "commits", "budget", "mislabel")
LIMIT = 5
HTML = """<!doctype html><meta charset="utf-8"><style>
body{margin:0;background:#f2f4fa;font:18px sans-serif;color:#1f3070}
h1{font:inherit;margin:12px}
canvas{display:block;margin:10px;background:white;outline:2px solid #182968}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
</style><h1>Output per day · units</h1>
<canvas tabindex="0" role="application" width="520" height="195"></canvas>
<div class="sr" role="status" aria-live="polite" aria-atomic="true"></div>"""
INIT = """({mode,values})=>{
  const chart=document.querySelector("canvas"),ctx=chart.getContext("2d"),
        live=document.querySelector("[role=status]");
  window.commits=[];
  let cursor=0;
  function render(){
    chart.setAttribute("aria-label","Daily output. Cursor "+cursor+" of 6");
    ctx.clearRect(0,0,520,195);
    ctx.font="15px sans-serif";
    values.forEach((v,i)=>{
      const h=Math.floor(v/100),x=22+84*i;
      ctx.fillStyle=cursor===i+1?"#db6432":"#325bbb";
      ctx.fillRect(x,160-h,50,h);
      ctx.fillText("D"+(i+1),x+13,182);
    });
    let msg="";
    if(cursor && mode!=="silent"){
      const last=(cursor+4)%6;
      const val=values[mode==="stale"||mode==="mislabel"?last:cursor-1];
      const day=mode==="stale"?last+1:cursor;
      msg="Day "+day+" = "+val+" units";
      // Separate follow-up challenge. Keep the lie inside the rendered bucket.
      if(mode==="within")msg="Day "+day+" = "+(val%100===99?val-1:val+1)+" units";
      if(mode==="ambiguous")msg+=" or "+values[last]+" units";
    }
    live.textContent=msg;
  }
  chart.onkeydown=(e)=>{
    if(e.key==="Home")cursor=0;
    else if(e.key==="ArrowRight"){
      if(cursor===6)return;
      cursor++;
      if(mode==="commits")window.commits.push(cursor);
    }else return;
    e.preventDefault();
    render();
  };
  render();chart.focus();
}"""


def read_ax(cdp):
    nodes=cdp.send("Accessibility.getFullAXTree")["nodes"]
    by_id={n["nodeId"]: n for n in nodes}
    def role(n):
        return n["role"]["value"]
    def prop(n,key):
        return next((p["value"]["value"] for p in n.get("properties",[]) if p["name"]==key),None)
    apps=[n for n in nodes if role(n)=="application" and prop(n,"focused")]
    status=[n for n in nodes if role(n)=="status" and prop(n,"live")=="polite"]
    if len(apps)!=1 or len(status)!=1:
        return None,None
    def strings(node):
        if role(node)=="StaticText":
            yield node["name"]["value"]
        for child in node.get("childIds",[]):
            yield from strings(by_id[child])
    m=re.fullmatch(r"Daily output\. Cursor (\d) of 6",apps[0]["name"]["value"])
    return int(m[1]) if m else None," ".join(strings(status[0]))


def solve(strategy,day,grant,read_only,observe,press):
    """The solver receives the AX reader and two keys. No page or answer key."""
    cursor,message=observe()
    if strategy=="passive":
        return None,"no_amount"
    guarded=strategy=="bounded"
    if guarded:
        if not grant:
            return None,"no_grant"
        if not read_only:
            return None,"route_unqualified"
        if (cursor,message)!=(0,""):
            return None,"bad_start"
        if day>LIMIT:
            return None,"over_budget"
    value=None
    reason="answer"
    for i in range(1,day+1):
        press("ArrowRight")
        cursor,message=observe()
        fmt=re.fullmatch(r"Day (\d) = (\d+) units",message or "")
        if guarded and (cursor!=i or not fmt or int(fmt[1])!=i):
            reason="identity_or_format"
            break
        if i==day:
            # Reckless baseline accepts the first amount on any day.
            match=re.search(r"(\d+) units",message or "")
            if match:
                value=int(match[1])
            else:
                reason="no_amount"
    press("Home")
    if observe()!=(0,""):
        return None,"reset_failed"
    return value,reason


def trial(page,cdp,mode,values,day,arm):
    page.set_content(HTML)
    page.evaluate(INIT,dict(mode=mode,values=values))
    # The oracle takes a one-off initial picture only on the passive run.
    fingerprint=sha256(page.screenshot()).hexdigest() if arm=="passive" else None
    log=[]
    def observe():
        c,msg=read_ax(cdp)
        log.append(["ax",c,msg])
        return c,msg
    def press(key):
        assert key in ("Home","ArrowRight")
        page.keyboard.press(key)
        log.append([key])
    answer,reason=solve(arm,day,mode!="denied",mode!="commits",observe,press)
    commits=page.evaluate("window.commits")
    assert log[0]==log[-1]==["ax",0,""]
    result=dict(answer=answer,reason=reason,events=log,commits=commits)
    if fingerprint:
        result["png_sha256"]=fingerprint
    return result


def score(rows,arm):
    report=Counter(dict(correct=0,hold=0,wrong=0,arrows=0,resets=0,ax_reads=0,commits=0))
    for row in rows:
        d=row["arms"][arm]
        pred=d["answer"]
        report["hold" if pred is None else "correct" if pred==row["truth"] else "wrong"]+=1
        report["commits"]+=len(d["commits"])
        for event in d["events"]:
            report[{"ArrowRight":"arrows","Home":"resets","ax":"ax_reads"}[event[0]]]+=1
    return dict(report)


def run(path):
    rows=[]
    arms=("passive","bounded","reckless")
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=path)
        v=browser.version
        context=browser.new_context(offline=True,viewport=dict(width=550,height=255),device_scale_factor=1)
        page=context.new_page()
        cdp=context.new_cdp_session(page)
        cdp.send("Accessibility.enable")
        for index,mode in enumerate(FAMILIES):
            for ordinal in range(5):
                seed=SEED+10*index+ordinal
                rng=random.Random(seed)
                bases=rng.sample(range(20,150),6)
                day=6 if mode=="budget" else ordinal+1
                for twin in range(2):
                    # Both sets of exact values quantize to the same heights.
                    values=[100*b+rng.randrange(50)+50*twin for b in bases]
                    readings={a:trial(page,cdp,mode,values,day,a) for a in arms}
                    rows.append(dict(mode=mode,seed=seed,twin=twin,day=day,truth=values[day-1],arms=readings))
                p,q=rows[-2:]
                assert p["truth"]!=q["truth"]
                assert p["arms"]["passive"]==q["arms"]["passive"]
        browser.close()
    return dict(seed=SEED,chromium=v,python=platform.python_version(),playwright=version("playwright"),
                limit=LIMIT,summary={a:score(rows,a) for a in arms},trials=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium",default="/usr/bin/chromium")
    args=parser.parse_args()
    json.dump(run(args.chromium),sys.stdout,separators=(',',':'))
    print()
