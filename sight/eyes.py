"""Which reader finds a button that exists only as pixels?   python3 -B eyes.py make DIR N | read READER DIR OUT | score OUT_JSON OUT...

make   draws N screens per look and case with sight.py's generator, on seeds used nowhere else, at normal and double size
read   shapes, rapid, windows, or a model behind a local llama server (vl, omni). Apple's reader is vision.swift, same output
score  gives every text reader the same rule: click only if exactly one line says the words, and no other line nearly does.
       A model is asked for boxes: click only if it returns exactly one. The click point is then checked against the drawn screen
"""
import base64,json,os,random,re,sys,time
from collections import Counter
from pathlib import Path
from sight import PAGE,STYLES,like,norm,screen
CASES=('there','absent','twice','half_covered')
def make(d,n):
    from playwright.sync_api import sync_playwright
    d=Path(d);d.mkdir(parents=True,exist_ok=True);out=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM']);ps={k:b.new_page(viewport=dict(width=900,height=600),device_scale_factor=k) for k in(1,2)}
        for p in ps.values():p.set_content(PAGE)
        # Rows marked dev only tell which number scale a model answers in. They are never scored.
        for i in range(int(n)*16+8):
            dev=i>=int(n)*16;style,case=(STYLES[i%4],'there') if dev else (STYLES[i%4],CASES[i//4%4]);want,s=screen(random.Random(8000000+i),'painted',case,style)
            for k,p in ps.items():p.evaluate('s=>draw(s)',s);p.screenshot(path=str(d/f'{i:03d}@{k}.png'))
            out.append(dict(i=i,dev=dev,style=style,case=case,want=want,items=[{k:v for k,v in x.items() if k in('text','x','y','w','h','lid')} for x in s['items']]))
        b.close()
    (d/'screens.json').write_text(json.dumps(out))
def ask(port,png,want):
    from urllib.request import Request,urlopen
    text=f'Detect all buttons labelled exactly "{want}". Response must be a JSON array: [{{"label": "...", "bbox": [x1, y1, x2, y2]}}, ...]. Coordinates are normalized to [0,1]. If there is no such button, answer [].'
    body=dict(temperature=0,max_tokens=300,messages=[dict(role='user',content=[dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(Path(png).read_bytes()).decode())),dict(type='text',text=text)])])
    r=json.loads(urlopen(Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'}),timeout=600).read())
    return r['choices'][0]['message']['content']
def read(reader,d,out):
    d=Path(d);S=json.loads((d/'screens.json').read_text());rows=[]
    if reader=='rapid':
        from rapidocr import RapidOCR
        e=RapidOCR()
    if reader=='windows':
        import winocr
        from PIL import Image
    if reader=='shapes':from sight import shapes
    for s in S:
        f=str(d/f"{s['i']:03d}@2.png");t=time.monotonic();row=dict(i=s['i'])
        if reader=='rapid':
            r=e(f);row['lines']=[dict(text=x,conf=100*float(c),x=float(sum(p[0] for p in b)/8),y=float(sum(p[1] for p in b)/8)) for b,x,c in zip(r.boxes if r.boxes is not None else [],r.txts or [],r.scores or [])]
        elif reader=='windows':
            r=winocr.recognize_pil_sync(Image.open(f).convert('RGBA'),'en');row['lines']=[]
            for l in r['lines']:
                w=[x['bounding_rect'] for x in l['words']];row['lines'].append(dict(text=l['text'],conf=100,x=(min(q['x'] for q in w)+max(q['x']+q['width'] for q in w))/4,y=(min(q['y'] for q in w)+max(q['y']+q['height'] for q in w))/4))
        elif reader=='shapes':row['lines']=[dict(text=b['text'],conf=b['conf'],x=b['x'],y=b['y']) for b in shapes(f,2)]
        else:row['answer']=ask(8080,d/f"{s['i']:03d}@1.png",s['want'])
        row['ms']=round(1000*(time.monotonic()-t));rows.append(row)
    Path(out).write_text(json.dumps(dict(reader=reader,rows=rows)))
def boxes(a):
    """A box closed with the wrong bracket still counts, and the same box said twice is one box."""
    out=[]
    for m in re.findall(r'\[\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*[\]}]',a or ''):
        x=[float(v) for v in m];w=lambda p,q,i:max(0,min(p[i+2],q[i+2])-max(p[i],q[i]))
        if not any(w(x,o,0)*w(x,o,1)>=.5*max(1e-9,min((x[2]-x[0])*(x[3]-x[1]),(o[2]-o[0])*(o[3]-o[1]))) for o in out):out.append(x)
    return out
inside=lambda x,y,b:b['x']<=x<=b['x']+b['w'] and b['y']<=y<=b['y']+b['h']
def hit(s,x,y):
    for b in s['items']:
        if b['lid'] and b['x']+b['w']*.45<=x<=b['x']+b['w']*1.05 and b['y']-2<=y<=b['y']+b['h']+2:return 'lid'
        if inside(x,y,b):return b['text']
SCALES={'0 to 1':(900,600),'0 to 1000':(.9,.6),'pixels':(1,1)}
def score(out,*files):
    d=json.loads((Path(files[0]).parent/'screens.json').read_text());by={s['i']:s for s in d};rows=[];info={}
    for f in files:
        o=json.loads(Path(f).read_text());name=o['reader'];model='answer' in o['rows'][0];scale=(1,1)
        if model:
            good={k:sum(any(hit(by[r['i']],(b[0]+b[2])/2*v[0],(b[1]+b[3])/2*v[1])==by[r['i']]['want'] for b in boxes(r['answer'])) for r in o['rows'] if by[r['i']]['dev']) for k,v in SCALES.items()}
            k=max(good,key=good.get);scale=SCALES[k];info[name]=dict(scale=k,found_on_8_dev_screens=good)
        for r in o['rows']:
            s=by[r['i']]
            if s['dev']:continue
            if model:p=[((b[0]+b[2])/2*scale[0],(b[1]+b[3])/2*scale[1]) for b in boxes(r['answer'])]
            else:
                same=[l for l in r['lines'] if norm(l['text'])==norm(s['want'])];near=[l for l in r['lines'] if l not in same and like(l['text'],s['want'])>=.8 and not set(norm(l['text']).split())>set(norm(s['want']).split())]
                # My own reader also knows which shapes it could not read, and stops for them.
                if name=='shapes':near+=[l for l in r['lines'] if l['conf']<60 or not norm(l['text'])]
                p=[(l['x'],l['y']) for l in same] if not near else []
            got=hit(s,*p[0]) if len(p)==1 else None
            res='nothing' if len(p)!=1 or got is None else 'guessed' if s['case']=='twice' and got==s['want'] else 'right' if got==s['want'] else 'wrong'
            rows.append(dict(reader=name,i=r['i'],style=s['style'],case=s['case'],want=s['want'],result=res,got=got,ms=r['ms']))
    Path(out).write_text(json.dumps(dict(info=info,rows=rows)));print(info)
    for n in dict.fromkeys(r['reader'] for r in rows):
        x=[r for r in rows if r['reader']==n];m=sorted(r['ms'] for r in x);print(n,'median ms',m[len(m)//2])
        for y in STYLES:print('  ',y,' | '.join(f"{c}: {dict(Counter(r['result'] for r in x if r['style']==y and r['case']==c))}" for c in CASES))
if __name__=='__main__':dict(make=make,read=read,score=score)[sys.argv[1]](*sys.argv[2:])
