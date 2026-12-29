"""Row 60, optional paired search controller. All routes map to the localhost fixture."""
import json,os,sys,socket,subprocess,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from compare import here,parse,search,bounded
from stream import Sites,Client,Stream,port,until,H

def submit(caller,first,second):
    # This controller is invoked only in explicit spoken-search mode.
    selected=bounded(parse(first),parse(second))
    if selected is None:
        return 'clarify'
    result=caller.event(dict(kind='final',text=first))
    if not result or not result.get('ok'):raise RuntimeError('dispatch did not start')
    return 'sent'

def trial(browser_port,r,follow):
    p=port()
    sites=Sites()
    with tempfile.TemporaryDirectory() as directory:
        db=directory+'/record'
        env=dict(os.environ,CUA_BROWSER=f'http://127.0.0.1:{browser_port}',
                 CUA_PLACES=json.dumps({'wikipedia.org':sites.url+'/wiki'}))
        server=subprocess.Popen([sys.executable,'-B',str(H/'service.py'),'serve',db,str(p)],env=env)
        try:
            def up():
                try:socket.create_connection(('127.0.0.1',p),.5).close();return True
                except OSError:return False
            until(up,30)
            key=Path(db+'.key').read_text()
            c=Client(p,'audio',key)
            goal=dict(site=sites.url,document=directory+'/notes')
            caller=Stream(c,goal)
            def idle():return not any(x['state'] in ('running','waiting') for x in c('doing')['steps'])
            caller.event(dict(kind='draft',text=r['heard']))
            assert not c('doing')['steps'] and sites.log==[]
            action=submit(caller,r['heard'],r['second_text'])
            until(idle,30)
            initial=list(sites.log)
            response='none'
            if action=='clarify':
                assert not c('doing')['steps'] and not initial
                response=follow
                if follow=='typed':
                    # A simulated person restates the full original command on another client.
                    other=Stream(Client(p,'typed',key),goal)
                    assert search(parse(r['text']))
                    assert other.event(dict(kind='final',text=r['text']))['ok']
                elif follow=='cancel':
                    caller.event(dict(kind='kws',word='ZEPHYR_CANCEL'))
                until(idle,30)
            want=[] if response=='cancel' else ['/wiki','/wiki/find?'+r['want'][1][1]]
            return dict(text=r['text'],voice=r['voice'],decision=action,initial=initial,
                        response=response,actual=list(sites.log),expected=want,matched=sites.log==want)
        finally:
            server.kill();server.wait()
            sites.http.shutdown();sites.http.server_close()

if __name__=='__main__':
    decoded={(x['text'],x['voice']):x['slow'] for x in map(json.loads,(here/'decoded.jsonl').read_text().splitlines())}
    with sync_playwright() as pw:
        debug=port()
        browser=pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM'],args=[f'--remote-debugging-port={debug}'])
        for r in map(json.loads,(here/'paired.jsonl').read_text().splitlines()):
            r['second_text']=decoded[r['text'],r['voice']]
            follow='cancel' if r['split']=='development' else 'typed'
            print(json.dumps(trial(debug,r,follow)),flush=True)
        browser.close()
