"""Open the built reader in headless Chromium at four widths, operate its controls and record what breaks.

python3 -B tools/check_reader.py OUTPUT     Needs Playwright. CU_CHROMIUM names the browser.
The page is supplied as content. Opening it from a file manager is not covered.
"""
import hashlib,json,os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def main(out):
    raw=(ROOT/'Computer-Use.html').read_bytes()
    rows=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CU_CHROMIUM','/usr/bin/chromium'))
        for width in (320,390,768,1340):
            page=b.new_page(viewport=dict(width=width,height=900))
            errors,network=[],[]
            page.on('pageerror',lambda e:errors.append(str(e)[:200]))
            page.on('console',lambda m:errors.append(m.text[:200]) if m.type=='error' else None)
            page.on('request',lambda r:network.append(r.url[:200]) if not r.url.startswith(('data:','about:','blob:')) else None)
            page.set_content(raw.decode(),wait_until='load')
            found=page.evaluate("""()=>{const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);
              return {duplicate_ids:ids.filter((x,i)=>ids.indexOf(x)!==i),
              missing_anchors:[...document.querySelectorAll('a[href^="#"]')].map(a=>a.getAttribute('href').slice(1)).filter(h=>h&&!document.getElementById(h)),
              sideways_overflow_px:document.documentElement.scrollWidth-innerWidth,chapter20:!!document.getElementById('c20')}}""")
            found['controls_operated']=page.evaluate("""()=>{let n=0;for(const e of document.querySelectorAll('article button,article summary')){e.click();n++}
              for(const s of document.querySelectorAll('article select'))for(const o of s.options){s.value=o.value;s.dispatchEvent(new Event('change',{bubbles:true}));n++}
              for(const i of document.querySelectorAll('article input[type=range],article input[type=checkbox],article input[type=radio]')){i.click();n++}return n}""")
            rows.append(dict(width=width,**found,errors=errors,network=network))
            page.close()
        data=dict(browser=b.version,page_sha256=hashlib.sha256(raw).hexdigest(),rows=rows)
        b.close()
    Path(out).write_text(json.dumps(data,indent=1)+'\n')
    print(json.dumps(rows))
if __name__=='__main__':main(sys.argv[1])
