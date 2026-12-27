"""Reproduce limited browser evidence checks, not a desktop benchmark.
Requirements: Python 3, Playwright, Chromium, Pillow, Tesseract (eng).
Run python3 Probe.py in a fresh directory. Uses one new offline browser context.
No screenshots are persisted. Use --chromium PATH to select a local binary.
"""
import argparse
from io import BytesIO
from pathlib import Path
import json, shutil, subprocess
from PIL import Image
from playwright.sync_api import sync_playwright

def check(browser):
    ctx=browser.new_context(viewport={'width':800,'height':520},device_scale_factor=1,offline=True)
    pg=ctx.new_page()
    cdp=ctx.new_cdp_session(pg)
    cdp.send("Accessibility.enable")
    screenshots=[]
    report={'browser':browser.version,'checks':[]}
    def load(markup):
        pg.set_content('<!doctype html><meta charset="utf-8"><style>body{margin:0}button{min-height:36px}</style>'+markup)
        pg.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))')
    def ax():
        nodes=cdp.send('Accessibility.getFullAXTree')['nodes']
        # Keep roles, names, values, state, descriptions and child counts in traversal order.
        # Drop backend identities, frame IDs and bounds. No claim about all assistive APIs.
        return [dict(role=n.get("role",{}).get("value"),name=n.get("name",{}).get("value"),
                     value=n.get("value",{}).get("value"),
                     description=n.get("description",{}).get("value"),
                     state={p['name']:p['value'].get('value') for p in n.get('properties',[])},
                     children=len(n.get('childIds',[]))) for n in nodes if not n.get('ignored')]
    def record(name,**observations):
        report['checks'].append(dict(name=name,captures=len(screenshots),**observations))
    def crop():
        bounds=pg.locator('canvas').bounding_box()
        assert bounds and bounds['width']*bounds['height']<800*520
        screenshots.append(bounds)
        return pg.screenshot(clip=bounds)
    # 1. Identify a focused control and verify the action through the browser AX tree.
    load('<label><input type="checkbox"> Weekly summaries</label>')
    pg.keyboard.press('Tab')
    def current():
        return next(n['state'] for n in ax() if n['role']=='checkbox' and n['name']=='Weekly summaries' and n['state'].get('focused'))
    before=current()['checked']
    pg.keyboard.press('Space')
    after=current()['checked']
    assert (before,after)==('false','true')
    record('checkbox',checked=[before,after])
    # 2. Distinguish duplicate labels using group ancestry. No images.
    load('<fieldset><legend>Email</legend><button>Apply</button></fieldset><fieldset><legend>SMS</legend><button>Apply</button></fieldset>')
    nodes=cdp.send('Accessibility.getFullAXTree')['nodes']
    byid={n['nodeId']:n for n in nodes}
    parents=[]
    for n in nodes:
        if n['role']['value']=='button' and n['name']['value']=='Apply':
            while n.get('parentId') and n['role']['value']!='group':
                n=byid[n['parentId']]
            parents.append(n.get('name',{}).get('value'))
    assert sorted(parents)==['Email','SMS']
    record('repeated labels',groups=parents)
    # 3. Compare two states where AX omits a color but a restricted SVG read supplies it.
    load('<svg width="50" height="50" role="img" aria-label="Signal"><circle cx="25" cy="25" r="22" fill="red"/></svg>')
    a=ax()
    fills=[pg.locator('circle').get_attribute('fill')]
    pg.locator('circle').evaluate('(el)=>el.setAttribute("fill","blue")')
    fills.append(pg.locator('circle').get_attribute('fill'))
    assert a==ax() and fills==['red','blue']
    record('svg declared fill',same_ax=True,fill=fills)
    # 4. A transparent button is still accessible. Hit testing detects an overlay blocking input.
    load('<button style="width:120px;opacity:0">Continue</button><div aria-hidden="true" style="position:absolute;inset:0;background:white"></div>')
    assert any(n['role']=='button' and n['name']=='Continue' for n in ax())
    hit=pg.evaluate('document.elementFromPoint(40,18).tagName')
    visible=pg.get_by_role('button').is_visible()
    assert visible and hit=='DIV'
    record('overlay',visible_by_playwright=visible,hit=hit,decision='do not click')
    # 5. Only the rendered bitmap changes. Fixture code knows the answer, the solving
    # step reads only the AX projection, serialized DOM and a clipped rendered sample.
    load('<canvas width="120" height="60" role="img" aria-label="Status light"></canvas>')
    colors=[]
    a,dom=ax(),pg.content()
    for color in ('red','blue'):
        pg.locator('canvas').evaluate("(el,c)=>{let g=el.getContext('2d');g.fillStyle=c;g.fillRect(0,0,120,60)}",color)
        assert ax()==a and pg.content()==dom
        colors.append(list(Image.open(BytesIO(crop())).convert('RGB').getpixel((60,30))))
    assert colors==[[255,0,0],[0,0,255]]
    record('bitmap light',same_ax=True,same_dom=True,rgb=colors)
    # 6. Use local OCR only for the missing text, then semantic keyboard delivery.
    load('<canvas width="360" height="96" role="img" aria-label="Reference"></canvas><br><label>Reference number<input></label>')
    pg.locator('canvas').evaluate("""el=>{let g=el.getContext('2d');g.fillStyle='white';g.fillRect(0,0,360,96);
    g.font='bold 58px monospace';g.fillStyle='black';g.fillText('482651',24,68)}""")
    assert '482651' not in json.dumps(ax()) and '482651' not in pg.content()
    result=subprocess.run(['tesseract','stdin','stdout','-l','eng','--psm','7','-c','tessedit_char_whitelist=0123456789'],
                          input=crop(),capture_output=True,check=True).stdout.decode().strip()
    assert result=='482651'
    pg.keyboard.press('Tab')
    assert any(n['role']=='textbox' and n['state'].get('focused') and n['name']=='Reference number' for n in ax())
    pg.keyboard.type(result)
    assert any(n['role']=='textbox' and n['value']==result for n in ax())
    record('bitmap text',ocr=result,ax_readback=True)
    # 7. A complete read of materialized controls can still omit requested records.
    load('<div role="list" aria-label="Invoices">'
         '<div role="listitem" aria-posinset="1" aria-setsize="2">'
         '<button>Invoice 370</button></div></div><button>Next record</button>')
    pg.evaluate("""() => document.querySelector('body > button').onclick=()=>{
      const row=document.querySelector('[role=listitem]');
      row.setAttribute('aria-posinset','2');
      row.querySelector('button').textContent='Invoice 371';
    }""")
    def buttons():
        return [n['name'] for n in ax() if n['role']=='button']
    first=buttons()
    assert 'Invoice 371' not in first and 'Invoice 370' in first
    pg.get_by_role('button', name='Next record').click()
    second=buttons()
    assert 'Invoice 371' in second and 'Invoice 370' not in second
    record('recycled row', before=first, after=second)
    # 8. The original button can survive a change that invalidates uniqueness.
    load('<button>Send</button><span>Time 1</span>')
    original=pg.get_by_role('button', name='Send').element_handle()
    matches=[buttons().count('Send')]
    pg.locator('span').evaluate("n=>n.textContent='Time 2'")
    matches.append(buttons().count('Send'))
    pg.evaluate("() => document.body.append(document.querySelector('button').cloneNode(true))")
    matches.append(buttons().count('Send'))
    assert matches==[1,1,2] and original.evaluate('el => el.isConnected')
    record('changed uniqueness', counts=matches, original_connected=True)
    # 9. Two new IDs on a page that selects the next item after removal.
    # All data exists only in the local test document. The fixture itself has
    # no idempotency. Compare an ID-only client and one enforcing goal scope.
    def notes(enforce_scope):
        load('<main aria-label="Note A"><button>Delete current</button></main><ul><li>A</li><li>B</li><li>C</li></ul>')
        pg.evaluate("""() => document.querySelector('button').onclick=()=>{
          document.querySelector('li').remove();
          document.querySelector('main').setAttribute('aria-label','Note '+document.querySelector('li').textContent);
        }""")
        def current_note():
            return next(n['name'] for n in ax() if n['role']=='main')
        bound=current_note()
        assert bound=='Note A'
        seen,dispatched=set(),[]
        for request_id in ('p','q'):
            if request_id in seen:
                continue
            seen.add(request_id)
            live=current_note()
            if enforce_scope and (live!=bound or len(dispatched)>=1):
                continue
            pg.get_by_role('button',name='Delete current').click()
            dispatched.append(live)
        return {'targets':dispatched,'remaining':pg.locator('li').all_text_contents()}
    naive,scoped=notes(False),notes(True)
    assert naive=={'targets':['Note A','Note B'],'remaining':['C']}
    assert scoped=={'targets':['Note A'],'remaining':['B','C']}
    record('shifted selection',request_id_only=naive,bound_and_limited=scoped)
    report['requested_clips']=screenshots
    previous=0
    for item in report['checks']:
        cumulative=item['captures']
        item['captures']=cumulative-previous
        previous=cumulative
    ctx.close()
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--chromium',default=shutil.which('chromium'))
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=args.chromium)
        data=check(browser)
        browser.close()
    print(json.dumps(data,indent=2))

