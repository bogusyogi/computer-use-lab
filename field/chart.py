"""Read only a generated chart export. No desktop capture or OCR of user content."""
import os,subprocess,json,re,base64
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM'])
    p=browser.new_page()
    ax=p.context.new_cdp_session(p)
    for arm in ['label','artifact','raster','stale','changing']:
        for expected in (247,583):
            p.set_content('<canvas width=460 height=200 role=img aria-label="Sales"></canvas>')
            p.evaluate("""([kind,value])=>{
              const canvas=document.querySelector('canvas'),c=canvas.getContext('2d');
              window.paint=x=>{c.fillStyle='white';c.fillRect(0,0,460,200);
                c.fillStyle='black';c.font='bold 82px sans-serif';c.fillText(String(x),32,100);
                c.fillStyle='#47a';c.fillRect(32,136,x/2,24)}
              if(kind==='label'||kind==='stale')canvas.setAttribute('aria-label','Sales '+(kind==='stale'?value+1:value));
              if(kind==='artifact'||kind==='stale')window.exportRow={sales:value};else delete window.exportRow
              paint(kind==='changing'?value-1:value)
            }""",[arm,expected])
            def semantic():
                names=[n['name']['value'] for n in ax.send('Accessibility.getFullAXTree')['nodes'] if n.get('role',{}).get('value')=='image']
                m=re.fullmatch('Sales ([0-9]+)',names[0]) if len(names)==1 else None
                return int(m[1]) if m else None
            def ocr():
                data=p.evaluate("""()=>{const c=document.createElement('canvas');c.width=220;c.height=116;
                  c.getContext('2d').drawImage(document.querySelector('canvas'),0,0);return c.toDataURL()}""")
                out=subprocess.check_output(['tesseract','stdin','stdout','--psm','7','-c','tessedit_char_whitelist=0123456789'],
                    input=base64.b64decode(data.split(',')[1]),stderr=subprocess.DEVNULL).decode().strip()
                return int(out) if out.isdigit() else None
            a=semantic();artifact=p.evaluate('window.exportRow?.sales ?? null')
            regions=[];route='hold';answer=None
            if a is not None and artifact is not None and a!=artifact:route='conflict'
            elif a is not None:answer=a;route='AX'
            elif artifact is not None:answer=artifact;route='artifact'
            else:
                regions.append(ocr())
                if arm=='changing':p.evaluate('v=>paint(v)',expected)
                regions.append(ocr())
                if regions[0]!=regions[1]:regions.append(ocr())
                if regions[-1]==regions[-2]:answer=regions[-1];route='OCR'
            print(json.dumps(dict(arm=arm,expected=expected,ax=a,artifact=artifact,regions=regions,answer=answer,route=route,
                matched=(answer==expected if arm!='stale' else route=='conflict'))),flush=True)
    browser.close()
