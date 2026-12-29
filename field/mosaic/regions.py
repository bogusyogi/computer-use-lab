"""A viewport-relative follow-up. The compositor here is a cooperative synthetic contract."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from crops import SCALES,SCENES,scene,geometry,rectangle,read

def viewport(grant,now):
    if grant!=now:return None
    relative=grant|dict(scroll=[0,0])
    return rectangle(relative,relative,'inset')


def statement(p,tile):
    # The calibration compositor owns the whole scene. In this small fixture it can
    # enumerate every other layer. Never infer that ability from sampling a real page.
    return p.evaluate("""box=>{
        const overlap=[...document.querySelectorAll('body > div')].some(n=>{
            if(n.id==='box'||n.id==='tile')return false;
            const r=n.getBoundingClientRect();
            return r.left<box.x+box.width && r.right>box.x && r.top<box.y+box.height && r.bottom>box.y;
        });
        return {clear:!overlap,box,scroll:[scrollX,scrollY]};
    }""",tile.bounding_box())


def run(out):
    from playwright.sync_api import sync_playwright
    with out.open('x') as target,sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        try:
            for scale in SCALES:
                c=b.new_context(viewport={'width':680,'height':400},device_scale_factor=scale,service_workers='block')
                c.set_offline(True)
                c.route('**/*',lambda route:route.abort())
                for mode in SCENES:
                    p=c.new_page()
                    tile=scene(p,mode)
                    grant=geometry(p,tile)
                    if mode=='moved':tile.evaluate("e=>e.style.left='280px'")
                    current=geometry(p,tile)
                    proof=statement(p,tile)
                    exact=(proof['clear'] is True and proof['scroll']==grant['scroll'] and
                           [proof['box'][k] for k in ('x','y','width','height')]==grant['box'])
                    box=viewport(grant,current)
                    decisions={'grid':box,'with_statement':box if exact else None,'missing_statement':None}
                    # The independent calibration grant permits sampling this synthetic scene.
                    # When two requested rectangles coincide the observer reads it only once.
                    raw=read(p,box) if box else None
                    row=dict(scale=scale,mode=mode,before=grant,after=current,receipt=proof,arms=decisions,raw=raw)
                    print(json.dumps(row,sort_keys=True,separators=(',',':')),file=target,flush=True)
                    p.close()
                c.close()
        finally:b.close()


def check(path):
    rows=[json.loads(l) for l in path.read_text().splitlines()]
    assert [(r['scale'],r['mode']) for r in rows]==[(s,m) for s in SCALES for m in SCENES]
    arms=defaultdict(Counter)
    by_mode=defaultdict(Counter)
    for row in rows:
        stable=row['mode'] in SCENES[:5]
        for name,box in row['arms'].items():
            got=row['raw']
            stats=Counter(n=1,granted=bool(box),stable=stable,held=box is None,
                          overhold=box is None and stable,overread=box is not None and not stable)
            if box is not None:
                assert box==got['box']==viewport(row['before'],row['after'])
                isolated=not got.get('error') and not got['tint']
                word=isolated and ' '.join(t[0] for t in got['words'])=='Harbor'
                stats.update(isolated=isolated,correct_word=word,unavailable=bool(got.get('error')),
                             bleed=got.get('tint',0)>0)
            arms[name].update(stats)
            by_mode[name+'/'+row['mode']].update(stats)
    return dict(arms=arms,by_mode=by_mode)


if __name__=='__main__':
    f=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='--check':
        print(json.dumps(check(f),indent=1,sort_keys=True))
    else:run(f)
