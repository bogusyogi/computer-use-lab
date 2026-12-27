"""Separate color fidelity, containment, and whether the target receives a click."""
from io import BytesIO
from pathlib import Path
import json,shutil
from PIL import Image
from playwright.sync_api import sync_playwright
CASES=['plain','clip','overlay','transparent_input','same_color','opacity','half','offcenter']
def run(p,case,k):
    x,y=32+7*k,31+4*k
    w,h=76+k*2,16+k
    ink='#005540'
    css=f'left:{x}px;top:{y}px;height:{h}px;width:{w}px'
    cover=''
    opacity=.5 if case=='opacity' else 1
    if case in ['overlay','transparent_input','same_color','half','offcenter']:
        c=ink if case=='same_color' else 'transparent' if case=='transparent_input' else '#ce5620'
        extra='pointer-events:none' if case=='overlay' else ''
        width=3 if case=='offcenter' else w//2 if case=='half' else w
        cover=f'<div style="position:absolute;{css};width:{width}px;background:{c};{extra}"></div>'
    p.set_content(f"""<body style="margin:0"><div id="frame" style="position:absolute;{css};width:{w-1 if case=='clip' else w}px;overflow:hidden">
    <button aria-label="Series A" style="border:none;padding:0;width:{w}px;height:{h}px;background:{ink};opacity:{opacity}"
      onclick="this.dataset.ok='yes'"></button></div>{cover}""")
    target=p.get_by_role('button',name='Series A')
    box=target.bounding_box()
    contained=target.evaluate('(b)=>b.offsetWidth<=b.parentElement.clientWidth')
    hit=target.evaluate('(b)=>{let r=b.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===b}')
    image=p.screenshot(clip=box)
    pixels=Image.open(BytesIO(image)).convert('RGB')
    full=pixels.getcolors()
    matches=dict((rgb,n) for n,rgb in full).get((0,85,64),0)
    same=matches==w*h
    p.mouse.click(x+w/2,y+h/2)
    received=target.get_attribute('data-ok')=='yes'
    return dict(case=case,k=k,structural=target.is_visible(),contained=contained,hit=hit,full_color=same,
                count=matches,area=w*h,bytes=len(image),received=received,
                expected_color=case in ['plain','transparent_input','same_color'],
                expected_click=case in ['plain','clip','overlay','opacity','half','offcenter'])
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=shutil.which('chromium'))
        p=b.new_page(viewport={'width':420,'height':240})
        p.context.set_offline(True)
        rows=[run(p,case,k) for case in CASES for k in range(6)]
        b.close()
    for fact in ['expected_color','received']:
        print(fact, {name:sum(r[name]==r[fact] for r in rows) for name in ['structural','contained','hit','full_color','expected_click']})
    Path('marker.json').write_text(json.dumps(rows,indent=2))

