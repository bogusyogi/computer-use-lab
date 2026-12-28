"""Find a button by its words on a screen never seen before.   python3 -B sight.py OUTPUT COHORT REPEATS

Each screen is drawn from a random seed: colours, size, font, place and neighbours. style = flat, shaded (the fill changes from top
to bottom), outline (no fill, only a border), busy (flat buttons on a background of 300 coloured discs). kind says what the application gives away:
exposed = normal buttons, painted = a canvas, so only pixels exist, mixed = some of each. The page itself logs which button got the click.
tree      asks the accessibility tree only
ocr       reads the picture with Tesseract and clicks the best match
ocr_sure  the same, but only one match, well read, and no near match anywhere. Read again at twice the size when unsure
both      tree first, ocr_sure when the tree has nothing. One name in the tree does not count if the picture shows a second one
shapes    finds every evenly filled block of button size, turns each into black on white, and reads them all on one sheet
best      tree first, then shapes. Acts only if exactly one block carries the name and no block that the tree does not explain is unread
"""
import difflib,hashlib,json,os,random,re,subprocess,sys,tempfile,time
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
from playwright.sync_api import sync_playwright
STYLES=('flat','shaded','outline','busy')
ARMS=('tree','ocr','ocr_sure','both','shapes','best')
WORDS=['Save','Save as','Send','Send all','Delete','Delete all','Archive','Approve','Approve all','Reject','Open','Open file','Close','Cancel','Export','Print','Share','Reply','Forward','Undo','Pay now','Pay later','Sign in','Sign out']
PAGE='''<!doctype html><body style="margin:0"><div id=r style="position:relative;width:900px;height:600px"></div><script>
window.got=[];window.draw=s=>{const r=document.getElementById('r');r.style.background=s.bg;r.replaceChildren();const c=document.createElement('canvas');c.width=900*devicePixelRatio;c.height=600*devicePixelRatio;c.style.cssText='position:absolute;left:0;top:0;width:900px;height:600px';r.append(c);const g=c.getContext('2d');g.scale(devicePixelRatio,devicePixelRatio);
 if(s.style==='busy'){let n=s.seed;const q=()=>(n=(n*48271)%2147483647)/2147483647;for(let i=0;i<300;i++){g.fillStyle=`rgb(${q()*255|0},${q()*255|0},${q()*255|0})`;g.beginPath();g.arc(q()*900,q()*600,4+q()*30,0,7);g.fill()}}
 for(const b of s.items){const line=s.style==='outline';if(b.painted){if(line){g.strokeStyle=b.ink;g.lineWidth=2;g.strokeRect(b.x+1,b.y+1,b.w-2,b.h-2)}else{g.fillStyle=b.fill;if(b.fill2){const z=g.createLinearGradient(0,b.y,0,b.y+b.h);z.addColorStop(0,b.fill);z.addColorStop(1,b.fill2);g.fillStyle=z}g.fillRect(b.x,b.y,b.w,b.h)}g.fillStyle=b.ink;g.font=b.size+'px '+b.font;g.textBaseline='middle';g.textAlign='center';g.fillText(b.text,b.x+b.w/2,b.y+b.h/2)}
  else{const e=document.createElement('button');e.textContent=b.text;e.style.cssText=`position:absolute;left:${b.x}px;top:${b.y}px;width:${b.w}px;height:${b.h}px;background:${line?'transparent':b.fill2?`linear-gradient(${b.fill},${b.fill2})`:b.fill};color:${b.ink};box-sizing:border-box;border:${line?'2px solid '+b.ink:'0'};padding:0;font:${b.size}px ${b.font}`;e.onclick=()=>got.push(b.i);r.append(e)}
  if(b.lid){const l=document.createElement('div');l.style.cssText=`position:absolute;left:${b.x+b.w*.45}px;top:${b.y-2}px;width:${b.w*.6}px;height:${b.h+4}px;background:${s.bg}`;l.onclick=()=>got.push('lid');r.append(l)}}
 c.onclick=v=>{const h=s.items.find(b=>b.painted&&v.offsetX>=b.x&&v.offsetX<=b.x+b.w&&v.offsetY>=b.y&&v.offsetY<=b.y+b.h);if(h)got.push(h.i)}}</script>'''
def lum(c):
    f=lambda v:v/12.92 if v<=.03928 else ((v+.055)/1.055)**2.4
    return sum(k*f(int(c[i:i+2],16)/255) for k,i in((.2126,1),(.7152,3),(.0722,5)))
def pair(rng):
    """Ink and fill with a readable contrast of 3 or more, as most real buttons have."""
    while True:
        a,b=('#%06x'%rng.randrange(1<<24) for _ in range(2));x,y=sorted((lum(a),lum(b)))
        if (y+.05)/(x+.05)>=3:return a,b
def readable(rng,back):
    while True:
        a='#%06x'%rng.randrange(1<<24);x,y=sorted((lum(a),lum(back)))
        if (y+.05)/(x+.05)>=3:return a
def screen(rng,kind,case,style):
    bg='#%06x'%rng.randrange(1<<24)
    want=rng.choice(WORDS);near=[w for w in WORDS if w!=want and (want in w or w in want)];rest=[w for w in WORDS if w!=want and w not in near];rng.shuffle(rest)
    words=[want]+near[:2]+rest[:9]
    if case=='absent':words=[w for w in words if w!=want]
    if case=='twice':words.append(want)
    cells=[(c,r) for c in range(4) for r in range(6)];rng.shuffle(cells);items=[]
    for i,(t,(c,r)) in enumerate(zip(words,cells)):
        ink,fill=pair(rng);fill2=None
        if style=='outline':ink=readable(rng,bg)
        if style=='shaded':
            # A fifth lighter or darker at the bottom, and still readable there.
            k=rng.choice([.8,1.2]);fill2='#'+''.join('%02x'%min(255,int(int(fill[i:i+2],16)*k)) for i in(1,3,5));x,y=sorted((lum(ink),lum(fill2)))
            if (y+.05)/(x+.05)<3:fill2=fill
        size=rng.choice([12,13,14,16,18]);w=rng.randint(130,190);h=rng.randint(30,44)
        items.append(dict(i=i,text=t,x=c*222+rng.randint(8,28),y=r*98+rng.randint(6,46),w=w,h=h,ink=ink,fill=fill,fill2=fill2,size=size,font=rng.choice(['sans-serif','serif','monospace']),painted=kind=='painted' or kind=='mixed' and rng.random()<.5,lid=case=='half_covered' and t==want))
    return want,dict(bg=bg,style=style,seed=rng.randrange(1,1<<30),items=items)
def read(png,scale):
    """Words as Tesseract reports them, joined into lines, with the lowest confidence of each line."""
    t=subprocess.run(['tesseract',png,'-','--psm','11','tsv'],capture_output=True,text=True).stdout.splitlines();k=t[0].split('\t');lines={}
    for l in t[1:]:
        d=dict(zip(k,l.split('\t')))
        if d.get('text','').strip() and float(d['conf'])>=0:lines.setdefault((d['block_num'],d['par_num'],d['line_num']),[]).append(d)
    out=[]
    for ws in lines.values():
        # Words far apart on one line belong to different buttons.
        run=[ws[0]]
        for a,b in zip(ws,ws[1:]+[None]):
            if b is None or int(b['left'])-int(a['left'])-int(a['width'])>1.2*int(a['height']):
                x0,x1=int(run[0]['left']),int(run[-1]['left'])+int(run[-1]['width']);y0=min(int(w['top']) for w in run);y1=max(int(w['top'])+int(w['height']) for w in run)
                out.append(dict(text=' '.join(w['text'] for w in run),conf=min(float(w['conf']) for w in run),x=(x0+x1)/2/scale,y=(y0+y1)/2/scale));run=[]
            if b is not None:run.append(b)
    return out
norm=lambda s:re.sub('[^a-z ]','',s.lower()).strip()
like=lambda a,b:difflib.SequenceMatcher(None,norm(a),norm(b)).ratio()
def sure(lines,want):
    same=[l for l in lines if norm(l['text'])==norm(want)]
    # An almost equal reading that is not another whole known phrase could be a second copy, read badly.
    maybe=[l for l in lines if norm(l['text'])!=norm(want) and like(l['text'],want)>=.8 and not(set(norm(l['text']).split())>set(norm(want).split()))]
    return same[0] if len(same)==1 and same[0]['conf']>=80 and not maybe else None
def blocks(png,scale):
    """Evenly filled blocks: one colour, 60 to 400 wide, 18 to 80 high, and mostly that colour. The page's own background is far larger."""
    a=np.asarray(Image.open(png).convert('RGB')).astype(int);key=a[...,0]*65536+a[...,1]*256+a[...,2];out=[]
    vals,n=np.unique(key,return_counts=True)
    for v in vals[(n>=700*scale*scale)&(n<=32000*scale*scale)]:
        lab,_=ndimage.label(key==v)
        for i,sl in enumerate(ndimage.find_objects(lab),1):
            h,w=sl[0].stop-sl[0].start,sl[1].stop-sl[1].start
            if 60*scale<=w<=400*scale and 18*scale<=h<=80*scale and (lab[sl]==i).mean()>=.6:
                d=np.abs(a[sl]-[v>>16,v>>8&255,v&255]).sum(2);out.append(dict(x=(sl[1].start+w/2)/scale,y=(sl[0].start+h/2)/scale,w=w/scale,ink=255-np.clip(255*d/max(1,d.max()),0,255).astype(np.uint8)))
    return out
def shapes(png,scale):
    """Each block becomes one row of a white sheet, so the reader sees plain black text and rows cannot be mixed up."""
    bs=blocks(png,scale)
    if not bs:return []
    H=64;rows=[]
    for b in bs:
        m=Image.fromarray(b['ink'][2*scale:-2*scale,2*scale:-2*scale]);m=m.resize((max(1,round(m.width*44/m.height)),44),Image.LANCZOS);rows.append(m)
    sheet=Image.new('L',(max(m.width for m in rows)+40,H*len(rows)),255)
    for i,m in enumerate(rows):sheet.paste(m,(20,H*i+10))
    f=png+'.sheet.png';sheet.save(f);t=subprocess.run(['tesseract',f,'-','--psm','6','tsv'],capture_output=True,text=True).stdout.splitlines();k=t[0].split('\t')
    for b in bs:b.update(text='',conf=0.);b['c']=[]
    for l in t[1:]:
        d=dict(zip(k,l.split('\t')))
        if d.get('text','').strip() and float(d['conf'])>=0:
            i=int((int(d['top'])+int(d['height'])/2)//H)
            if i<len(bs):bs[i]['text']+=' '+d['text'];bs[i]['c'].append(float(d['conf']))
    for b in bs:b['conf']=min(b.pop('c'),default=0.);b.pop('ink')
    return bs
def choose(arm,p,want,shot):
    if arm in('shapes','best'):
        # Read at twice the size. Where the tree names a block, its name is known and need not be read.
        bs=shapes(shot(2),2);tree=[]
        if arm=='best':
            for e in p.get_by_role('button').all():
                c=e.bounding_box();tree.append((e.inner_text(),c))
        known=lambda b:next((n for n,c in tree if c['x']<=b['x']<=c['x']+c['width'] and c['y']<=b['y']<=c['y']+c['height']),None)
        loose=[b for b in bs if known(b) is None];same=[b for b in loose if norm(b['text'])==norm(want) and b['conf']>=60];doubt=[b for b in loose if b not in same and (b['conf']<60 or not norm(b['text']) or like(b['text'],want)>=.8 and not set(norm(b['text']).split())>set(norm(want).split()))]
        named=[(n,c) for n,c in tree if n==want]
        if len(named)+len(same)!=1 or doubt:return None
        return ('at',p.get_by_role('button',name=want,exact=True).first) if named else ('xy',same[0]['x'],same[0]['y'])
    b=p.get_by_role('button',name=want,exact=True);n=b.count() if arm in('tree','both') else 0
    if arm=='tree':return ('at',b.first) if n==1 else None
    one=read(shot(1),1)
    if arm=='ocr':
        best=max(one,key=lambda l:like(l['text'],want),default=None);return ('xy',best['x'],best['y']) if best and like(best['text'],want)>=.6 else None
    if arm=='both' and n:
        if n>1:return None
        c=b.first.bounding_box();other=[l for l in one if norm(l['text'])==norm(want) and not(c['x']<=l['x']<=c['x']+c['width'] and c['y']<=l['y']<=c['y']+c['height'])]
        return ('at',b.first) if not other else None
    s=sure(one,want) or sure(read(shot(2),2),want);return ('xy',s['x'],s['y']) if s else None
def main(out,cohort,repeats):
    rows=[]
    with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM']);pages={k:b.new_page(viewport=dict(width=900,height=600),device_scale_factor=k) for k in(1,2)}
        for q in pages.values():q.set_content(PAGE)
        seed=0
        for rep in range(int(repeats)):
            for kind,style in[(k,y) for k in('exposed','painted','mixed') for y in STYLES]:
                for case in('there','absent','twice','half_covered'):
                    seed+=1;want,s=screen(random.Random(5000000+seed),kind,case,style)
                    for arm in ARMS:
                        for q in pages.values():q.evaluate('s=>{got.length=0;draw(s)}',s)
                        def shot(k):
                            f=f'{d}/{k}.png';pages[k].screenshot(path=f);return f
                        p=pages[1];t=time.monotonic();c=choose(arm,p,want,shot);ms=1000*(time.monotonic()-t)
                        if c:
                            try:c[1].click(timeout=800) if c[0]=='at' else p.mouse.click(c[1],c[2])
                            except Exception:pass
                        got=p.evaluate('got');ids=[i['i'] for i in s['items'] if i['text']==want]
                        if case=='twice' and got:r='guessed'
                        elif any(g not in ids for g in got):r='wrong'
                        elif got:r='right'
                        else:r='nothing'
                        rows.append(dict(id=len(rows)+1,seed=seed,style=style,kind=kind,case=case,arm=arm,want=want,result=r,ms=round(ms)))
        v=b.version;b.close()
    tv=subprocess.run(['tesseract','--version'],capture_output=True,text=True).stdout.splitlines()[0]
    Path(out).write_text(json.dumps(dict(cohort=cohort,browser=v,ocr=tv,source=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),rows=rows)))
    for style in STYLES:
        for kind in('exposed','painted','mixed'):
            for case in('there','absent','twice','half_covered'):print(style,kind,case,' | '.join(f"{a}: {dict(Counter(r['result'] for r in rows if (r['style'],r['kind'],r['case'],r['arm'])==(style,kind,case,a)))}" for a in ARMS))
    for a in ARMS:x=sorted(r['ms'] for r in rows if r['arm']==a);print(a,'median ms',x[len(x)//2])
if __name__=='__main__':main(*sys.argv[1:])
