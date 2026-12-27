"""Rendered-area sensing experiment. Python 3.10+, Playwright, Chromium, Pillow.
The controller gets a query, an AX/DOM projection, and a clipped screenshot API.
The answer key comes from disjoint painted areas, never from screenshots.
"""
from base64 import b64decode
from collections import Counter
from importlib.metadata import version
from io import BytesIO
from itertools import product
import argparse
import json
import math
import platform
import random
import statistics
import sys
import time

from PIL import Image
from playwright.sync_api import sync_playwright

SEED = 730211
W, H = 800, 520
COLORS = {'red': '#d23c32', 'blue': '#2464c8', 'gray': '#8b9295'}
RGB = {tuple(bytes.fromhex(v[1:])): k for k, v in COLORS.items()}
CASES = ('ax', 'dom', 'tiles', 'cover', 'bands', 'tie', 'knife')
ARMS = ('ax', 'declared', 'center', 'fixed', 'jitter', 'certified', 'target', 'viewport')
ROWS = (2, 0, 4, 1, 3)


def vote(red, blue, total):
    return 'red' if red * 2 > total else 'blue' if blue * 2 > total else None


def fixture(family, seed, twin):
    """Paint nested rectangles. Areas below are final non-overlapping counts."""
    g = random.Random(seed)
    n = g.choice((100, 150, 200))
    pitch = n // 5
    x, y = g.randrange(50, W - n - 130), g.randrange(60, H - n - 15)
    a, b = g.sample(['red','blue'], 2)
    patches = []
    def paint(color, xx=0, yy=0, width=n, height=n):
        patches.append((COLORS[color],xx,yy,width,height))
    speaker = declared = None
    if family in ('ax', 'dom'):
        declared = b if twin else a
        if family == 'ax':
            speaker = declared
        paint(declared)
        area_a = 0 if twin else n*n
    elif family == 'tiles':
        tiles = list(range(25))
        g.shuffle(tiles)
        count = g.randrange(13, 23)
        if twin:
            count = 25 - count
        paint(b)
        for tile in tiles[:count]:
            paint(a, (tile % 5)*pitch, (tile // 5)*pitch, pitch, pitch)
        area_a = count * pitch**2
    elif family == 'cover':
        speaker = declared = a
        paint(a)
        length = (4 if twin else 3)*pitch
        paint(b, pitch, pitch, length, length)
        area_a = n*n-length**2
    elif family == 'bands':
        paint(b if twin else a)
        for row in range(5):
            paint(a, 0, row*pitch+pitch//2, n, 1)
        area_a = n*5 if twin else n*n
    elif family == 'tie':
        paint(a if twin else b)
        paint(b if twin else a, 0, 0, n//2, n)
        area_a = n*n//2
    elif family == 'knife':
        paint(b)
        paint(a, 0, 0, n//2, n)
        paint(a if twin else b, n//2 if twin else n//2-1, g.randrange(n), 1, 1)
        area_a = n*n//2 + (1 if twin else -1)
    else:
        raise ValueError('unknown task')
    name = f'Channel {g.randrange(1000,9999)}'
    attrs = f'aria-label="{name}' + (f' {speaker}' if speaker else '') + '"'
    if declared:
        attrs += f' data-state="{declared}"'
    theme = g.choice(['#172533', '#ebeadd'])
    markup = f'''<!doctype html><meta charset="utf-8">
    <style>body{{margin:0;background:{theme};font:20px sans-serif}}
    img,canvas{{position:absolute}}</style>
    <div style="color:#999;padding:10px">Signal wall</div>
    <canvas role="img" {attrs} width="{n}" height="{n}"
     style="left:{x}px;top:{y}px"></canvas>
    <canvas role="img" aria-label="Channel A red" width="75" height="75"
     style="left:700px;top:70px;background:#d23c32"></canvas>
    <canvas role="img" aria-label="Channel B blue" width="75" height="75"
     style="left:700px;top:185px;background:#2464c8"></canvas>'''
    areas = {a: area_a, b: n*n-area_a}
    return markup, patches, name, areas, [x,y,n,n]


def observe(cdp, question):
    # No access to painting instructions or the canvas backing store.
    nodes = cdp.send('Accessibility.getFullAXTree')['nodes']
    matches = [x for x in nodes if x['role']['value']=='image' and
               x['name']['value'].split()[:2] == question.split()]
    assert len(matches)==1
    target=matches[0]
    key={'backendNodeId':target['backendDOMNodeId']}
    ax = target['name']['value'][len(question):].strip() or None
    raw = cdp.send('DOM.describeNode',key)['node']['attributes']
    declared=dict(zip(raw[::2],raw[1::2])).get('data-state')
    box = cdp.send('DOM.getBoxModel',key)['model']['content']
    assert all(x == int(x) for x in box)
    point = list(map(int,box))
    return ax, declared, [point[0],point[1],point[2]-point[0],point[5]-point[1]]


def measure(cdp, geometry, arm, jseed):
    x,y,n,h=geometry
    assert n==h and n%10==0
    pitch=n//5
    ledger=[]
    def read(l,t,w,h):
        clip=dict(x=l,y=t,width=w,height=h,scale=1)
        data=cdp.send('Page.captureScreenshot', dict(format='png',clip=clip,fromSurface=True))['data']
        png=b64decode(data)
        frame=Image.open(BytesIO(png)).convert('RGB')
        assert frame.size==(w,h)
        ledger.append([l,t,w,h,len(png)])
        return frame
    def counts(image):
        raw=image.getcolors(maxcolors=16)
        assert raw is not None and all(RGB.get(rgb) in ('red','blue') for _,rgb in raw)
        return Counter({RGB[c]: k for k,c in raw})
    start=time.perf_counter_ns()
    answer=None
    if arm in ('target','viewport','center'):
        if arm=='target':
            img=read(x,y,n,h)
        if arm=='viewport':
            img=read(0,0,W,H).crop((x,y,x+n,y+h))
        if arm=='center':
            img=read(x+n//2,y+n//2,1,1)
        qty=counts(img)
        answer=vote(qty['red'],qty['blue'],img.width*img.height)
    elif arm in ('fixed','jitter'):
        g=random.Random(jseed)
        qty=Counter()
        for row in ROWS:
            offset=g.randrange(pitch) if arm=='jitter' else pitch//2
            qty.update(counts(read(x,y+pitch*row+offset,n,1)))
            answer=vote(qty['red'],qty['blue'],n*5)
            if answer:
                break
    elif arm=='certified':
        # Upper/lower area bounds. Every unobserved pixel can oppose the lead.
        qty=Counter()
        for top,height in ((pitch,3*pitch),(0,pitch),(4*pitch,pitch)):
            qty.update(counts(read(x,y+top,n,height)))
            answer=vote(qty['red'],qty['blue'],n*h)
            if answer:
                break
    else:
        raise ValueError(arm)
    elapsed=(time.perf_counter_ns()-start)//1000
    return dict(answer=answer,clips=ledger,us=elapsed)


def summarize(rows,arm):
    decisions=[r['results'][arm] for r in rows]
    timings=[d['us'] for d in decisions if 'us' in d]
    clips=[c for d in decisions for c in d['clips']]
    stats=Counter()
    for row,d in zip(rows,decisions):
        kind=('correct' if d['answer']==row['truth'] else 'abstain' if d['answer'] is None else 'wrong')
        if row['truth'] is None:
            kind='correct_hold' if d['answer'] is None else 'wrong'
        stats[kind]+=1
    return dict(n=len(rows),**{k:stats[k] for k in ('correct','correct_hold','abstain','wrong')},
                calls=len(clips),pixels=sum(w*h for _,_,w,h,_ in clips),
                bytes=sum(length for *_,length in clips),
                p50_ms=round(statistics.median(timings)/1000,3) if timings else None,
                p95_ms=round(sorted(timings)[math.ceil(len(timings)*.95)-1]/1000,3) if timings else None)


def run(path, families=CASES, generate=fixture, run_seed=SEED):
    records=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=path,args=['--disable-dev-shm-usage'])
        context=browser.new_context(offline=True,viewport=dict(width=W,height=H),device_scale_factor=1)
        page=context.new_page()
        cdp=context.new_cdp_session(page)
        cdp.send('Accessibility.enable')
        cdp.send('DOM.enable')
        version_browser=browser.version
        cases=list(product(range(len(families)),range(8),range(2)))
        rng=random.Random(run_seed)
        rng.shuffle(cases)
        for a,index,twin in cases:
            family=families[a]
            seed=run_seed+100*a+index
            html,patches,name,areas,expected=generate(family,seed,twin)
            page.set_content(html)
            page.evaluate('''async patches=>{
                const ctx=document.querySelector('canvas').getContext('2d');
                for(const [color,x,y,w,h] of patches){ctx.fillStyle=color;ctx.fillRect(x,y,w,h)}
                await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
            }''', patches)
            ax,dom,geometry=observe(cdp,name)
            assert geometry==expected
            results=dict(ax=dict(answer=ax,clips=[]),declared=dict(answer=dom or ax,clips=[]))
            order=list(ARMS[2:])
            rng.shuffle(order)
            for arm in order:
                results[arm]=measure(cdp,geometry,arm,seed+10000)
            truth=vote(areas['red'],areas['blue'],sum(areas.values()))
            assert truth==results['target']['answer']==results['viewport']['answer']==results['certified']['answer']
            records.append(dict(family=family,seed=seed,twin=twin,target=geometry,truth=truth,area=areas,results=results))
        browser.close()
    return dict(seed=run_seed,chromium=version_browser,playwright=version('playwright'),pillow=version('Pillow'),
                python=platform.python_version(),viewport=[W,H],summary={a:summarize(records,a) for a in ARMS},
                trials=records)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium', default='/usr/bin/chromium')
    args=parser.parse_args()
    json.dump(run(args.chromium),sys.stdout,separators=(',',':'))
    print()
