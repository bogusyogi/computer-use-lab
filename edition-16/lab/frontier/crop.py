"""Is the legend fully visible inside the plot? Layout against a small picture. python3 -B crop.py OUTPUT COHORT REPEATS
layout  the device's own check (drivers.Page.check). It reads boxes and hit tests, and no pixels.
crop    one screenshot of the plot only, compared with the legend's known size and color. Nothing is sent anywhere.
both    layout first. A crop only when layout says yes or does not know. A disagreement is unknown, never a yes.
The truth of each case is fixed by how the lab builds it. Sizes, places and colors vary at random.
"""
import io,json,platform,random,sys,tempfile
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'durable')]
import shards
from PIL import Image
from drivers import Page
from harness import chromium,grant
CASES=dict(inside=True,scrolled_box=True,scaled=True,clear_cover=True,below=False,above=False,half=False,right=False,invisible=False,faded=False,covered=False,cover_ignores_mouse=False,clip_path=False,same_color=False,canvas_inside=True,canvas_cut=False,canvas_covered=False,missing=False)
BUILD='''([c,p,k,color,under])=>{document.getElementById('lab')?.remove();const old=document.getElementById('plot');if(old)old.id='old-plot';const ok=document.getElementById('key');if(ok)ok.id='old-key';
 const w=document.createElement('div');w.id='lab';w.style.cssText='position:fixed;left:0;top:0;width:100vw;height:100vh;background:#fff;z-index:5';document.body.append(w);
 const plot=document.createElement('div');plot.id='plot';plot.style.cssText=`position:absolute;left:${p.x}px;top:${p.y}px;width:${p.w}px;height:${p.h}px;overflow:hidden;background:${c==='same_color'?color:under}`;w.append(plot);
 const css=`position:absolute;left:${k.x}px;top:${k.y}px;width:${k.w}px;height:${k.h}px;background:${color};`;
 const lid=(extra)=>{const l=document.createElement('div');l.style.cssText=`position:absolute;left:${k.x-2}px;top:${k.y-2}px;width:${k.w+4}px;height:${k.h+4}px;z-index:3;${extra}`;plot.append(l)};
 if(c.startsWith('canvas')){const v=document.createElement('canvas');v.width=p.w;v.height=p.h;plot.append(v);const g=v.getContext('2d');g.fillStyle=color;g.fillRect(c==='canvas_cut'?p.w-k.w/2:k.x,k.y,k.w,k.h);if(c==='canvas_covered'){g.fillStyle=under;g.fillRect(k.x,k.y,k.w/2,k.h)}return}
 if(c==='missing')return;
 const e=document.createElement('div');e.id='key';e.style.cssText=css+({below:`top:${p.h+5}px`,above:`top:${-k.h-5}px`,half:`top:${p.h-k.h/2}px`,right:`left:${p.w-k.w/2}px`,invisible:'visibility:hidden',faded:'opacity:0',clip_path:'clip-path:inset(0 50% 0 0)',scaled:'transform:scale(1)'}[c]||'');
 if(c==='scrolled_box'){const b=document.createElement('div');b.style.cssText='position:absolute;inset:0;overflow:auto';b.append(e);plot.append(b)}else plot.append(e);
 if(c==='covered')lid(`background:${under}`);if(c==='cover_ignores_mouse')lid(`background:${under};pointer-events:none`);if(c==='clear_cover')lid('background:transparent')}'''
def look(png,k,color):
    """Fully visible means the legend's color fills one box of the legend's own size. Edges may blend by a pixel."""
    im=Image.open(io.BytesIO(png)).convert('RGB')
    want=tuple(int(color[i:i+2],16) for i in (1,3,5))
    hit=[(i%im.width,i//im.width) for i,q in enumerate(im.getdata()) if max(abs(a-b) for a,b in zip(q,want))<=6]
    if not hit:return 'contradicted',im.width*im.height
    xs,ys=[x for x,_ in hit],[y for _,y in hit]
    w,h=max(xs)-min(xs)+1,max(ys)-min(ys)+1
    full=abs(w-k['w'])<=1 and abs(h-k['h'])<=1 and len(hit)>=.97*(k['w']-1)*(k['h']-1)
    return ('satisfied' if full else 'contradicted'),im.width*im.height
def main(out,cohort,repeats):
    rows,rng=[],random.Random(cohort)
    with tempfile.TemporaryDirectory(prefix='cu-crop-',ignore_cleanup_errors=True) as tmp,chromium(tmp) as (endpoint,page,version):
        d=Page(endpoint,True)
        page.evaluate("()=>reset('chart1','doc19',false)")
        g=grant('chart1','keyed',verb='select')
        g['write']=g['open']['requirements'][0]
        for rep in range(int(repeats)):
            for case,truth in CASES.items():
                p=dict(x=rng.randint(5,60),y=rng.randint(5,60),w=rng.randint(160,320),h=rng.randint(90,200))
                k=dict(w=2*rng.randint(10,30),h=2*rng.randint(6,14))
                k.update(x=rng.randint(4,p['w']-k['w']-4),y=rng.randint(4,p['h']-k['h']-4))
                color,under=rng.sample(['#c02020','#2040c0','#108040','#808000','#602080','#f0f0f0','#303030'],2)
                page.evaluate(BUILD,[case,p,k,color,under])
                layout=d.check(g,dict(kind='fits',object='chart1'))['result']
                crop,px=look(page.screenshot(clip=dict(x=p['x'],y=p['y'],width=p['w'],height=p['h'])),k,color)
                both=layout if layout=='contradicted' else crop if layout=='unknown' else 'satisfied' if crop=='satisfied' else 'unknown'
                for arm,said,cost in (('layout',layout,0),('crop',crop,px),('both',both,0 if layout=='contradicted' else px)):
                    want='satisfied' if truth else 'contradicted'
                    rows.append(dict(id=len(rows)+1,case=case,variant=arm,rep=rep,truth=truth,said=said,pixels=cost,result='right' if said==want else 'unknown' if said=='unknown' else 'false_yes' if said=='satisfied' else 'false_no'))
        d.lane.run(lambda:d.pw.stop(),timeout=5)
        d.lane.pool.shutdown()
    data=dict(cohort=cohort,browser=version,platform=platform.platform(),sources=dict(shards.sources(),**{'frontier/crop.py':shards.sha(HERE/'crop.py')}),rows=rows)
    Path(out).write_text(json.dumps(data))
    for k,v in sorted(Counter((r['variant'],r['case'],r['result']) for r in rows if r['result']!='right').items()):print(*k,v)
    for a in ('layout','crop','both'):print(a,dict(Counter(r['result'] for r in rows if r['variant']==a)),'pixels',sum(r['pixels'] for r in rows if r['variant']==a))
if __name__=='__main__':main(*sys.argv[1:])
