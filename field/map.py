"""Local fixtures. Select from Chromium AX only. Observe effects at the loopback receiver."""
import json,os,time,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright

LOG=[]
class Receiver(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers()
        self.wfile.write(b'<title>Workspace</title>')
    def do_POST(self):
        LOG.append(self.path);self.send_response(204);self.end_headers()
def tree(c):
    nodes=c.send('Accessibility.getFullAXTree')['nodes']
    return [n['name']['value'] for n in nodes if n.get('role',{}).get('value')=='button']
def win(c):
    return c.send('Browser.getWindowForTarget')['windowId']
def panel(page,app,version,doc):
    cmd,other,hidden={'library':('Pin book','Bookmark','Options'),'studio':('Render chart','Preview','File')}[app]
    label=cmd+' '+doc
    # A changed build adds a sibling, duplicate, hidden command or absent label.
    items=[(label,doc),(other,'other')]
    if version=='reorder':items.reverse()
    if version=='duplicate':items.insert(0,(label,'second'))
    if version=='hidden':items=[(hidden,'open')]
    if version=='unlabelled':items=[('',doc)]
    page.evaluate("""([items,label,doc])=>{
      document.body.replaceChildren();window.done=false;
      function add([text,id]){
        let b=document.createElement('button');b.textContent=text;
        b.onclick=()=>{if(id==='open'){b.remove();add([label,doc]);return}
          fetch('/'+id,{method:'POST'}).then(()=>window.done=true)};
        document.body.append(b)
      } items.forEach(add)
    }""",[items,label,doc])
    return label,hidden

def run():
    site=ThreadingHTTPServer(('127.0.0.1',0),Receiver)
    threading.Thread(target=site.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM'])
        ctx=b.new_context()
        main,other=ctx.new_page(),ctx.new_page()
        for p in (main,other):p.goto(f'http://127.0.0.1:{site.server_port}/')
        c,d=[ctx.new_cdp_session(p) for p in (main,other)]
        assert win(c)==win(d)
        for app in ('library','studio'):
            label,menu=panel(main,app,'initial','Q3')
            pos=tree(c).index(label)
            panel(other,app,'initial','Q4')
            for version in ('stable','reorder','hidden','duplicate','unlabelled'):
                for arm in ('live','map','recipe','both'):
                    LOG.clear()
                    main.bring_to_front()
                    panel(main,app,version,'Q3')
                    assert main.evaluate('document.hasFocus()')
                    other.bring_to_front()
                    assert other.evaluate('document.hasFocus()')
                    start=time.monotonic()
                    names=tree(c);used='held';revealed=False
                    # A map must validate both uniqueness and name at the stored index.
                    if arm in ('map','both') and names[pos:pos+1]==[label] and names.count(label)==1:
                        used='map'
                    elif arm!='map':
                        if arm in ('recipe','both') and label not in names and names==[menu]:
                            main.get_by_role('button',name=menu,exact=True).click()
                            names=tree(c);revealed=True
                        if names.count(label)==1:used='lookup'
                    if used!='held':
                        main.get_by_role('button',name=label,exact=True).click()
                        main.wait_for_function('window.done')
                    elapsed=round(1000*(time.monotonic()-start),1)
                    focus=other.evaluate('document.hasFocus()')
                    want=version in ('stable','reorder','hidden')
                    print(json.dumps(dict(app=app,version=version,arm=arm,route=used,
                        revealed=revealed,expected=['/Q3'] if want else [],actual=list(LOG),
                        focus_preserved=focus,same_window=win(c)==win(d),ms=elapsed)),flush=True)
        b.close()
    site.shutdown();site.server_close()
if __name__=='__main__':run()
