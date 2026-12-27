"""After an AX candidate, read two pixels at the predicted bar edge."""
from base64 import b64decode
from importlib.metadata import version
from io import BytesIO
import argparse
import json
import random
import sys

from PIL import Image
from playwright.sync_api import sync_playwright
from interrogate import SEED, trial, score


def verify_edge(cdp,day,amount):
    if amount is None or not 2000<=amount<15000:
        return None,None
    nodes=cdp.send("Accessibility.getFullAXTree")["nodes"]
    chart,=[n for n in nodes if n["role"]["value"]=="application"]
    box=cdp.send("DOM.getBoxModel",{"backendNodeId":chart["backendDOMNodeId"]})["model"]["content"]
    assert box[2]-box[0]==520 and box[5]-box[1]==195
    # Trusted fixture layout. The solver has no access to values or chart buffers.
    x=int(box[0])+47+84*(day-1)
    y=int(box[1])+159-amount//100
    clip=dict(x=x,y=y,width=1,height=2,scale=1)
    raw=b64decode(cdp.send("Page.captureScreenshot",dict(format="png",clip=clip,fromSurface=True))["data"])
    frame=Image.open(BytesIO(raw)).convert("RGB")
    assert frame.size==(1,2)
    colors=[frame.getpixel((0,i)) for i in range(2)]
    ok=colors==[(255,255,255),(50,91,187)]
    return amount if ok else None,dict(clip=[x,y,1,2],rgb=colors,png_bytes=len(raw),ax_label=chart["name"]["value"])


def run(path):
    rows=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=path)
        v=browser.version
        context=browser.new_context(offline=True,viewport=dict(width=550,height=255),device_scale_factor=1)
        page=context.new_page()
        cdp=context.new_cdp_session(page)
        cdp.send("Accessibility.enable")
        cdp.send("DOM.enable")
        for index,mode in ((0,"clear"),(7,"mislabel"),(8,"within")):
            for ordinal in range(5):
                seed=SEED+10*index+ordinal
                rng=random.Random(seed)
                bases=rng.sample(range(20,150),6)
                day=ordinal+1
                for twin in range(2):
                    values=[100*b+rng.randrange(50)+50*twin for b in bases]
                    ax=trial(page,cdp,mode,values,day,"bounded")
                    answer,obs=verify_edge(cdp,day,ax["answer"])
                    assert obs
                    edge=dict(answer=answer,events=[["ax",obs["ax_label"]]],commits=[],evidence=obs)
                    rows.append(dict(mode=mode,seed=seed,twin=twin,day=day,truth=values[day-1],
                                     arms=dict(bounded=ax,edge=edge)))
        browser.close()
    return dict(seed=SEED,chromium=v,pillow=version("Pillow"),
                summary={a:score(rows,a) for a in ("bounded","edge")},
                geometry_queries=len(rows),captures=len(rows),pixels=len(rows)*2,
                png_bytes=sum(r["arms"]["edge"]["evidence"]["png_bytes"] for r in rows),trials=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chromium",default="/usr/bin/chromium")
    args=parser.parse_args()
    json.dump(run(args.chromium),sys.stdout,separators=(',',':'))
    print()
