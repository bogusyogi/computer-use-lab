"""Separate font transfer. Only an in-memory fictional catalogue. Never dispatch an answer."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter_ns

PAIRS=(('Mill','Mlll'),('Illume','llume'),('Oriel','Qriel'),('Burn','Bum'),('Clove','Dove'),('Vista','Vlsta'),
       ('Sparrow','Finch'),('Kite','Anchor'),('Dawn','Dusk'),('Marigold','Tulip'),('Fjord','Brook'),('Pebble','Cliff'))
FONTS={'body':('30px "DejaVu Sans"',1),'small':('13px "DejaVu Sans"',1),
       'serif':('27px "DejaVu Serif"',1),'mono':('24px "DejaVu Sans Mono"',1),
       'italic':('italic 25px "Liberation Serif"',1),'condensed':('24px "DejaVu Sans"',.65)}
PAINT="""([names,font,scale])=>{
  const cells=[...document.querySelectorAll('canvas')];
  const log=[];
  for(let i=0;i<cells.length;i++){
    const c=cells[i], pen=c.getContext('2d');
    pen.setTransform(1,0,0,1,0,0);pen.fillStyle='#fff';pen.fillRect(0,0,c.width,c.height);
    pen.font=font;pen.textAlign='center';pen.textBaseline='middle';pen.fillStyle='#182849';
    pen.translate(c.width/2,c.height/2);pen.scale(scale,1);
    const width=pen.measureText(names[i]).width*scale;
    if(width>=c.width-6)throw new Error('needs more space');
    pen.fillText(names[i],0,0);
    log.push([names[i],width,pen.font]);
  }
  return log;
}"""


def second(png):
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    r=subprocess.run(['/usr/bin/tesseract','stdin','stdout','-l','eng','--psm','8','tsv'],
        env={**os.environ,'OMP_THREAD_LIMIT':'1'},input=png,capture_output=True,check=True,timeout=8)
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=round((after.ru_utime-before.ru_utime+after.ru_stime-before.ru_stime)*1e6)
    tokens=[]
    for line in r.stdout.decode().splitlines()[1:]:
        cols=line.split('\t',11)
        if len(cols)==12 and cols[0]=='5':tokens.append([cols[-1],round(float(cols[-2]),4)])
    return tokens,cpu


def render(out):
    from playwright.sync_api import sync_playwright
    from surface import ocr
    with out.open('x') as target,sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,chromium_sandbox=True)
        try:
            c=b.new_context(service_workers='block',viewport=dict(width=540,height=140),device_scale_factor=1)
            c.set_offline(True)
            c.route('**/*',lambda r:r.abort())
            p=c.new_page()
            p.set_content("""<!doctype html><title>Files</title>
               <style>canvas{position:absolute;top:30px;left:20px}canvas+canvas{left:280px}</style>
               <canvas width=240 height=48></canvas><canvas width=240 height=48></canvas>""")
            for f,(font,scale) in FONTS.items():
                for i,pair in enumerate(PAIRS):
                    assert all(name.isalpha() for name in pair) and pair[0].casefold()!=pair[1].casefold()
                    drawn=p.evaluate(PAINT,[pair,font,scale])
                    if [a[0] for a in drawn]!=list(pair):raise ValueError('display changed')
                    for j,name in enumerate(pair):
                        box=dict(x=20+260*j,y=30,width=240,height=48)
                        png=p.screenshot(clip=box,scale='css',type='png')
                        a,cpu,elapsed=ocr(png)
                        alt,cpu_alt=second(png)
                        record=dict(font=f,pair=i,side=j,box=box,source=drawn[j],mode7=a,mode8=alt,
                                    cpu7=cpu,cpu8=cpu_alt,sha256=sha256(png).hexdigest(),chromium=b.version)
                        print(json.dumps(record,separators=(',',':'),sort_keys=True),file=target,flush=True)
                print(f,'complete',flush=True)
        finally:b.close()


def edit(x,y):
    prior=list(range(len(y)+1))
    for i,a in enumerate(x,1):
        current=[i]
        for j,b in enumerate(y,1):
            current.append(min(prior[j]+1,current[-1]+1,prior[j-1]+(a!=b)))
        prior=current
    return prior[-1]


def text(tokens):return ' '.join(v[0] for v in tokens).casefold()


def single(tokens):
    return text(tokens) if len(tokens)==1 and tokens[0][0].isalpha() and tokens[0][1]>=75 else None


def decide(reading,query):
    if None in reading:return None
    picks=[i for i,name in enumerate(reading) if name==query]
    return picks[0] if len(picks)==1 else None


def check(path):
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    assert [(r['font'],r['pair'],r['side']) for r in rows]==[(f,i,j) for f in FONTS for i in range(12) for j in (0,1)]
    chars=defaultdict(Counter)
    task=defaultdict(Counter)
    fonts=defaultdict(Counter)
    wrong=[]
    for row in rows:
        x=PAIRS[row['pair']][row['side']]
        assert row['source'][0]==x and 0<row['source'][1]<234
        for m in ('7','8'):
            reading=row['mode'+m]
            a,b=x.casefold(),text(reading)
            good=single(reading)
            chars[m].update(n=1,letters=len(a),distance=edit(a,b),correct=a==b,
                            admitted=good is not None,wrong_admitted=good is not None and good!=a,
                            cpu_us=row['cpu'+m])
    for k in range(0,len(rows),2):
        pair=rows[k:k+2]
        a=[text(r['mode7']) for r in pair]
        z=[single(r['mode7']) for r in pair]
        accepted=[a if a==single(r['mode8']) else None for a,r in zip(z,pair)]
        source=[r['source'][0].casefold() for r in pair]
        q=source+[source[0]+'x']
        assert len(set(q))==3
        for name,reading in (('text',a),('qualified',z),('agree',accepted),('provider',source)):
            for j,query in enumerate(q):
                pred=decide(reading,query)
                positive=j<2
                wrong_pick=pred is not None and pred!=j
                if wrong_pick:wrong.append([pair[0]['font'],pair[0]['pair'],name,j,pred])
                stats=Counter(queries=1,positive=positive,absent=not positive,
                    correct_pick=positive and pred==j,wrong=wrong_pick,unresolved_positive=positive and pred is None,
                    absent_proof=not positive and name=='provider',absent_held=not positive and pred is None and name!='provider')
                task[name].update(stats)
                fonts[name+'/'+pair[0]['font']].update(stats)
    return dict(captures=len(rows),character_scores=chars,arms=task,by_font=fonts,wrong=wrong)


if __name__=='__main__':
    f=Path(sys.argv[1])
    if len(sys.argv)>2 and sys.argv[2]=='--check':print(json.dumps(check(f),sort_keys=True,indent=1))
    else:render(f)
