import sys,tempfile,time,os,signal,threading,http.server,functools
sys.path.insert(0,'/home/lab/snap/edition-14/lab/durable');sys.dont_write_bytecode=True
from harness import chromium,HERE
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(HERE)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
A=f'http://127.0.0.1:{srv.server_port}/receiver.html';B=f'http://localhost:{srv.server_port}/receiver.html'
def renderers(b):
    s=b.new_browser_cdp_session();r=[p['id'] for p in s.send('SystemInfo.getProcessInfo')['processInfo'] if p['type']=='renderer'];s.detach();return r
for how in ('sigstop','busy'):
  for move in ('none','reload','crossorigin'):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t,chromium(t) as (ep,page,v):
        page.goto(A);page.evaluate('()=>reset("item","doc19",false)')
        box=page.locator('#control').bounding_box();x,y=box['x']+box['width']/2,box['y']+box['height']/2
        first=page.evaluate('()=>look().instance')
        ids=renderers(page.context.browser);cdp=page.context.new_cdp_session(page)
        later=lambda m,a:cdp._impl_obj._connection._loop.create_task(cdp._impl_obj.send(m,a))
        if how=='busy':page.evaluate('()=>setTimeout(()=>{const e=Date.now()+2500;while(Date.now()<e){}},50)');time.sleep(.3)
        else:
            for p in ids:os.kill(p,signal.SIGSTOP)
        for kind in ('mousePressed','mouseReleased'):later('Input.dispatchMouseEvent',dict(type=kind,x=x,y=y,button='left',clickCount=1))
        page.wait_for_timeout(200)   # Lets the two events leave for the browser.
        if move=='reload':later('Page.reload',{})
        if move=='crossorigin':later('Page.navigate',dict(url=B))
        page.wait_for_timeout(600)
        if how=='sigstop':
            for p in ids:
                try:os.kill(p,signal.SIGCONT)
                except ProcessLookupError:pass
        page.wait_for_timeout(3500)
        page.wait_for_function('()=>typeof look==="function"')
        s=page.evaluate('()=>trace()')
        print(how,move,'newdoc',s['instance']!=first,'url',page.url.split('/')[2].split(':')[0],'inputs',len(s['inputs']),'commits',len(s['commits']),flush=True)
