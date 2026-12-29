"""Local calibration using only white and blue test text inside a magenta reference field."""
from collections import Counter,defaultdict
from io import BytesIO
import json
import math
from pathlib import Path
import sys


SCALES=(1,1.25,1.5,2)
SCENES=('aligned','fractional','top_scroll','container','frame','clipped','overlay','moved')
RULES=('viewport','outer','inner','inset')
STYLES="""<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; frame-src 'self'">
<style>
html,body{margin:0;background:#f0f}
#tile{position:absolute;left:50px;top:55px;width:240px;height:48px;
font:bold 29px/48px "DejaVu Sans";color:#003fb8;background:white;text-align:center}
</style>"""
TILE='<div id="tile">Harbor</div>'
FRAME='<iframe style="position:absolute;left:101.375px;top:94.625px;border:0;width:400px;height:215px"></iframe>'
SCROLL='<div id="box" style="position:absolute;top:42.75px;left:63.5px;width:370px;height:166px;overflow:auto">'
MEASURE="""e=>{
 const r=e.getBoundingClientRect();
 let clipped=r.x<0||r.y<0||r.right>innerWidth||r.bottom>innerHeight;
 for (let n=e.parentElement;n;n=n.parentElement){
    const s=getComputedStyle(n),p=n.getBoundingClientRect();
    if([s.overflowX,s.overflowY].some(v=>['auto','clip','hidden','scroll'].includes(v)))
       clipped=clipped||r.left<p.left||r.top<p.top||r.right>p.left+n.clientWidth||r.bottom>p.top+n.clientHeight
 }
 let grid=true;
 for(const x of [r.left+3,r.left+r.width/2,r.right-3])for(const y of [r.top+3,r.top+r.height/2,r.bottom-3])
    if(document.elementFromPoint(x,y)!==e)grid=false;
 return {clipped,grid};
}"""


def scene(p,mode):
    if mode=='frame':
        p.set_content(STYLES+FRAME)
        p.locator('iframe').evaluate('(el,html)=>{el.srcdoc=html}',STYLES+TILE)
        tile=p.frame_locator('iframe').locator('#tile')
        tile.wait_for(state='visible',timeout=4000)
        return tile
    inner=TILE
    if mode in ('fractional','overlay'):
        inner+='<style>#tile{left:50.375px;top:55.6875px}</style>'
    if mode=='top_scroll':
        inner+='<style>#tile{top:397.375px} body{height:960px}</style>'
    if mode in ('container','clipped'):
        inner=SCROLL+TILE+'<div style="height:640px"></div></div><style>#tile{top:240.3125px}</style>'
    if mode=='overlay':
        inner+='<div style="position:absolute;left:88px;top:70px;width:6px;height:12px;background:#f0f"></div>'
    p.set_content(STYLES+inner)
    if mode=='top_scroll':p.evaluate('window.scrollTo(0,280)')
    if mode in ('container','clipped'):p.evaluate('v=>document.querySelector("#box").scrollTop=v',200 if mode=='container' else 252)
    return p.locator('#tile')


def geometry(p,tile):
    b=tile.bounding_box()
    return dict(box=[b[k] for k in ['x','y','width','height']],scroll=p.evaluate('[scrollX,scrollY]'),
                **tile.evaluate(MEASURE))


def rectangle(granted,current,rule):
    x,y,w,h=granted['box']
    sx,sy=granted['scroll']
    if rule=='viewport':return [round(v) for v in [x,y,w,h]]
    x+=sx
    y+=sy
    if rule=='outer':
        l,t=math.floor(x),math.floor(y)
        return [l,t,math.ceil(x+w)-l,math.ceil(y+h)-t]
    if granted['clipped'] or not granted['grid'] or granted!=current:return None
    margin=2 if rule=='inset' else 0
    l,t=math.ceil(x)+margin,math.ceil(y)+margin
    w,h=math.floor(x+w)-margin-l,math.floor(y+h)-margin-t
    if min(w,h)<16:return None
    return [l,t,w,h]


def read(p,box):
    from PIL import Image
    from playwright.sync_api import Error
    from surface import ocr
    try:
        png=p.screenshot(clip=dict(zip(('x','y','width','height'),box,strict=True)),type='png',scale='device')
    except Error as exc:
        if 'Clipped area is either empty or outside' not in str(exc):raise
        return dict(box=box,error='clip_outside')
    with Image.open(BytesIO(png)) as img:
        pure=tint=ink=0
        for n,color in img.getcolors(img.width*img.height):
            r,g,b=color[:3]
            if (r,g,b)==(255,0,255):pure+=n
            if min(r-g,b-g)>=8:tint+=n
            if b-r>70 and g>r:ink+=n
        dims=[img.width,img.height]
    tokens,cpu,wall=ocr(png)
    return dict(box=box,dims=dims,pure=pure,tint=tint,ink=ink,words=tokens,ocr_us=cpu,wall_us=wall)


def run(out,resume=False):
    from playwright.sync_api import sync_playwright
    prior=[json.loads(l) for l in out.read_text().splitlines()] if resume else []
    keys=[(row['scale'],row['mode']) for row in prior]
    if keys!=[(s,k) for s in SCALES for k in SCENES][:len(keys)]:raise ValueError('incomplete prefix')
    with out.open('a' if resume else 'x') as target,sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,chromium_sandbox=True,executable_path='/usr/bin/chromium')
        try:
            for scale in SCALES:
                context=b.new_context(viewport={'width':680,'height':400},device_scale_factor=scale,
                                      service_workers='block')
                context.set_offline(True)
                context.route('**/*',lambda r:r.abort())
                for mode in SCENES:
                    if (scale,mode) in keys:continue
                    p=context.new_page()
                    tile=scene(p,mode)
                    before=geometry(p,tile)
                    if mode=='moved':tile.evaluate("e=>e.style.left='280px'")
                    after=geometry(p,tile)
                    images=[]
                    refs={}
                    arms={}
                    for rule in RULES:
                        box=rectangle(before,after,rule)
                        if box is None:
                            arms[rule]=None
                            continue
                        if tuple(box) not in refs:
                            refs[tuple(box)]=len(images)
                            images.append(read(p,box))
                        arms[rule]=refs[tuple(box)]
                    row=dict(scale=scale,mode=mode,version=b.version,before=before,after=after,images=images,arms=arms)
                    print(json.dumps(row,separators=(',',':'),sort_keys=True),file=target,flush=True)
                    p.close()
                print('complete',scale,flush=True)
                context.close()
        finally:b.close()


def score(out):
    rows=[json.loads(line) for line in out.read_text().splitlines()]
    assert [(r['scale'],r['mode']) for r in rows]==[(s,k) for s in SCALES for k in SCENES]
    by_arm=defaultdict(Counter)
    by_mode=defaultdict(Counter)
    samples=0
    for r in rows:
        samples+=len(r['images'])
        for name,idx in r['arms'].items():
            mode=r['mode']
            group='stable' if mode in SCENES[:5] else mode
            stats=Counter(n=1)
            candidate=rectangle(r['before'],r['after'],name)
            if idx is None:
                assert candidate is None
                stats['held']+=1
            else:
                x=r['images'][idx]
                assert candidate==x['box']
                if x.get('error'):
                    stats['unavailable']+=1
                    by_arm[name+'/'+group].update(stats)
                    by_mode[mode+'/'+name].update(stats)
                    continue
                word=' '.join(t[0] for t in x['words'])
                readable=word=='Harbor'
                stats.update(read=1,pure_surround=x['pure']>0,any_tint=x['tint']>0,tinted_pixels=x['tint'],
                             ink=x['ink']>0,word=readable,isolated_and_readable=not x['tint'] and readable)
            by_arm[name+'/'+group].update(stats)
            by_mode[mode+'/'+name].update(stats)
    return dict(scenes=len(rows),unique_reads=samples,arm=by_arm,detail=by_mode)


if __name__=='__main__':
    f=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='--check':
        print(json.dumps(score(f),indent=1,sort_keys=True))
    else:run(f,len(sys.argv)>2 and sys.argv[2]=="--resume")
