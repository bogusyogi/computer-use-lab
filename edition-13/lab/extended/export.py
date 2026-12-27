"""Browser-to-native Save, using only the private Xorg and D-Bus instance."""
from matrix import *
import http.server,threading,contextlib
from collections import Counter
from pathlib import Path

PAGE="""<!doctype html><meta charset="utf-8"><title>Lab report</title>
<h1>Chart A</h1>
<button aria-pressed="false" id="right">Legend right</button>
<button id="send">Export chart</button>
<output>Left</output>
<script>
const state=document.querySelector('output');
const event=x=>fetch('/trace',{method:'POST',body:x});
let choice='left';
right.onclick=ev=>{choice='right';right.setAttribute('aria-pressed','true');state.textContent='Right';event('right-'+ev.isTrusted)};
send.onclick=async ev=>{
 try {
 event('export-'+ev.isTrusted+'-active-'+navigator.userActivation.isActive);
 const handle=await window.showSaveFilePicker({suggestedName:'evidence.svg'});
 event('picked');
 const writer=await handle.createWritable();
 const svg='<svg xmlns="http://www.w3.org/2000/svg" width="120" height="70"><rect id="chart" width="60" height="60" fill="teal"/><rect id="legend" x="'+(choice=='right'?80:0)+'" width="30" height="8" fill="orange"/></svg>';
 await writer.write(svg);
 await writer.close();
 event('closed');
 state.textContent='Done';
 }catch(e){state.textContent=e.name;event(e.name+' '+e.message);}
};
event('ready-'+typeof(window.showSaveFilePicker));
</script>"""

@contextlib.contextmanager
def source(page):
    events=[]
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            if self.path!='/':return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type','text/html')
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            self.wfile.write(page.encode())
        def do_POST(self):
            if self.path!='/trace':return self.send_error(404)
            events.append(self.rfile.read(min(int(self.headers['Content-Length']),170)).decode('utf-8'))
            self.send_response(204)
            self.end_headers()
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
    t=threading.Thread(target=server.serve_forever,daemon=True)
    t.start()
    try:yield f'http://127.0.0.1:{server.server_port}/',events
    finally:
        server.shutdown()
        server.server_close()
        t.join()

def instance(c,home,url):
    args=['/usr/lib/chromium/chromium','--user-data-dir='+str(home/'private'),
          '--disable-background-networking','--disable-sync','--no-first-run','--disable-dev-shm-usage',
          '--no-default-browser-check','--disable-gpu','--disable-component-update','--force-renderer-accessibility',
          '--app='+url]
    return c.child(args,cwd=home,env=dict(os.environ,HOME=str(home)))

def probe(c):
    home=c.root/'exp'
    home.mkdir()
    (home/'Downloads').mkdir()
    with source(PAGE) as (url,events),instance(c,home,url) as p:
        for _ in range(80):
            if p.poll()!=None:raise RuntimeError('chromium exited '+str(p.returncode))
            if events:break
            c.pump(.1)
        c.pump(.75)
        print('events',events,'wins',wins(p.pid),'apps',list(c.apps(p.pid)),flush=True)
        a,=list(c.apps(p.pid))
        def scan():
            return list(walk(c,a,('menu bar','table','list','tree','tree table')))
        def snapshot(nodes):
            return [(c.role(x),c.name(x).replace(str(home),'[home]').replace(url,'[local]')[:64]) for x in nodes]
        first=scan()
        start=snapshot(first)
        print('first',len(first),[x for x in start if x[1]][:20],flush=True)
        for label in ['Legend right','Export chart']:
            matches=[x for x in first if c.name(x)==label and c.role(x) in ('button','push button','toggle button')]
            if len(matches)!=1:break
            assert c.call(matches[0],'Action','DoAction','(i)',0)
            c.pump(.7)
        last=snapshot(scan())
        print('last',len(last),[x for x in last if x[1]][-26:],events,flush=True)
        return dict(summary=dict(first=len(first),last=len(last),events=events),initial=start,final=last)

def run(c,mode):return probe(c)
