"""The application's logs and two documents are the oracle. Only disposable headless tabs."""
import json,os,sqlite3,sys,tempfile,time,subprocess,socket
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'journey'))
from journey import Reports,Client,port,until,H
from callers import Voice,Script

def one(pw,case,audio):
    site=Reports()
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);doc=d/'notes';other=d/'old'
        doc.write_text('Initial\n');other.write_text('Keep me\n')
        qt=None;bound=case.startswith('desktop_bound_')
        if case.startswith('desktop_'):
            qt=subprocess.Popen(['/usr/bin/python3','-B',str(ROOT/'field/desktop.py'),temp],
                 stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
            ready=json.loads(qt.stdout.readline())
            assert ready['focus'] and not ready['active_is_target']
        db=str(d/'record');p=port();debug=port()
        browser=pw.chromium.launch(executable_path=os.environ['CU_CHROMIUM'],args=[f'--remote-debugging-port={debug}'])
        # CDP's default context is the one the service uses.
        driver=pw.chromium.connect_over_cdp(f'http://127.0.0.1:{debug}')
        ctx=driver.contexts[0];personal=ctx.new_page();personal.goto(site.url+'r/r17')
        def serve():
            proc=subprocess.Popen([sys.executable,'-B',str(H/'service.py'),'serve',db,str(p)],
                env=dict(os.environ,CUA_QT_FIXTURE=temp if bound else '',CUA_BROWSER=f'http://127.0.0.1:{debug}'),stdout=subprocess.DEVNULL)
            def up():
                try:socket.create_connection(('127.0.0.1',p),.3).close();return True
                except OSError:return False
            until(up,30);return proc
        server=serve()
        try:
            key=Path(db+'.key').read_text()
            sql=sqlite3.connect(db,timeout=10,isolation_level=None)
            goal=dict(site=site.url,document=str(doc),report='northwind report')
            script=Script(Client(p,'start',key),goal);job=script.begin()
            until(lambda:script.status()['state']=='choose',45)
            spoken=case.startswith('desktop_bound_audio')
            if spoken:
                first=Voice(Client(p,'first',key),goal);first.job=job
                prior=first.hear(audio['the first one'])
                assert prior['item']['id']=='r17'
            else:prior=script.first()
            speak=Voice(Client(p,'voice',key),goal);speak.job=job
            assert speak.inherit_choice(prior)
            typed=not spoken and case.startswith(('typed','desktop'))
            phrase=lambda x:x if typed else audio[x]
            result=speak.hear(phrase('no the other one'))
            assert result.get('item',{}).get('id')=='r18',result.get('ask')
            # A different client knows the job, but has never asked for approval.
            fresh=Voice(Client(p,'fresh',key),goal);fresh.job=job
            unbound=fresh.hear('Yes.')
            assert not unbound['ok']
            if case=='speech_unclear':
                response=speak.hear(phrase('yes archive the finance one'))
                st=script.status()
                assert not response['ok'] and st['state']=='confirm' and site.log==[] and doc.read_text()=='Initial\n'
                return dict(case=case,state=st['state'],archive=[],note=False,clarified=bool(response.get('ask')),matched=True)
            def mark(name,val):sql.execute('insert or replace into hooks values(?,?)',(name,val))
            def wait(name,val='waiting'):
                until(lambda:sql.execute('select 1 from hooks where name=? and state=?',(name,val)).fetchone(),45,name)
            mark('pressing','wait')
            saved_crash=case.endswith('_recover')
            if saved_crash:mark('after_save','die')
            crash=case.endswith('restart')
            mark('after_archive','die' if crash else 'wait')
            assert speak.hear(audio['yes please'] if spoken else 'Yes, archive the finance one.')['ok']
            wait('pressing')
            personal.bring_to_front()
            report=next(t for t in ctx.pages if t.url.endswith('/r/r18'))
            window=lambda page:ctx.new_cdp_session(page).send('Browser.getWindowForTarget')['windowId']
            same=window(report)==window(personal)
            focused=lambda:personal.evaluate("document.hasFocus() && document.visibilityState==='visible'")
            personal.evaluate("""() => { window.interruptions=[];
              window.addEventListener('blur',()=>interruptions.push('blur'));
              document.addEventListener('visibilitychange',()=>interruptions.push(document.visibilityState));
            }""")
            before=focused()
            doc.write_text('Initial\nOutside edit\n')
            mark('pressing','go')
            wait('after_archive','died' if crash else 'waiting')
            during=focused()
            if bound:
                qt.stdin.write(case.split('_',1)[1]+'\n');qt.stdin.flush()
                assert json.loads(qt.stdout.readline())['result']=='armed'
            if crash:
                server.kill();server.wait();server=serve()
                Client(p,'resume',key)('resume',job=job)
            else:
                assert fresh.hear(phrase('what is happening'))['state']=='ready'
                assert fresh.hear(audio['be quiet'] if spoken else 'Stop talking.')['ok']
                assert fresh.status()['state']=='ready'
                if case.endswith('cancel'):assert fresh.hear(phrase('cancel that'))['ok']
                mark('after_archive','go')
            if saved_crash:
                wait('after_save','died')
                server.kill();server.wait();server=serve()
                Client(p,'resume',key)('resume',job=job)
            hold=bound and case.endswith(('modal','callback','_late'))
            end='stopped' if hold else 'cancelled' if case.endswith('cancel') else 'done'
            def terminal():
                r=fresh.status()
                return r if r['state'] in ('done','cancelled','stopped') and not r['worker'] else None
            r=until(terminal,45);after=focused()
            personal.wait_for_timeout(300)
            interruptions=personal.evaluate('window.interruptions')
            text=doc.read_text()
            expected='Initial\nOutside edit\n'+('NW-2042\n' if end=='done' or case.endswith('_late') else '')
            proven=r['steps'].get('archive',{}).get('state')
            ok=(site.log==['r18'] and text==expected and other.read_text()=='Keep me\n'
                and r['state']==end and proven=='proven' and same and before and during and after and not interruptions)
            if qt:
                mode='inspect' if bound else case.split('_',1)[1]
                qt.stdin.write(mode+'\n');qt.stdin.flush()
                check=json.loads(qt.stdout.readline())
                merged=check['live'].count('NW-2042')==1 and 'My draft' in check['live'] and 'Outside edit' in check['live']
                preserved=check['old']==ready['old'] and 'My draft' in check['live'] and not check['active_is_target']
                if bound:
                    preserved=preserved and (not case.endswith(('callback','_late')) or 'Callback draft' in check['live'])
                    matched=ok and preserved and check['clipboard_intact'] and (not merged if hold else merged and check['focus'])
                    if hold and not case.endswith('_late'):matched=matched and r['steps']['save']['state']=='not done'
                    if case.endswith('_late'):matched=matched and r['steps']['save']['state']=='partial'
                    return dict(case=case,expected=end,actual=r['state'],archive=site.log,receipt=proven,
                        clipboard=check['clipboard_intact'],save=r['steps'].get('save',{}).get('state'),disk_notes=text.count('NW-2042'),
                        live_notes=check['live'].count('NW-2042'),drafts_preserved=preserved,
                        same_window=same,browser_focus=[before,during,after],interruptions=interruptions,other_tab_focused=check['focus'],matched=matched)
                return dict(case=case,service_state=r['state'],archive=list(site.log),disk_ok=ok,
                        qt=check['qt'],editor=check['result'],focused=check['focus'],preserved=preserved,
                        merged=merged,reported_complete_before_live_check=r['state']=='done',
                        whole_job_verified=ok and merged and preserved and check['focus'])
            return dict(case=case,expected=end,state=r['state'],receipt=proven,archive=list(site.log),
                note=text.count('NW-2042'),outside_preserved=text.startswith('Initial\nOutside edit\n'),
                other_untouched=other.read_text()=='Keep me\n',same_window=same,focus=[before,during,after],
                unbound_yes_refused=True,matched=ok,seconds=round(time.monotonic()-start,2))
        finally:
            if qt:
                qt.stdin.write('close\n');qt.stdin.flush();qt.wait(timeout=5)
            server.kill();server.wait();browser.close();site.http.shutdown();site.http.server_close()
if __name__=='__main__':
    audio={r['source']:r['heard'] for r in map(json.loads,Path(__file__).with_name('speech.jsonl').read_text().splitlines()) if r['voice']=='slt'}
    more=Path(__file__).with_name('additional.jsonl')
    if more.exists():audio.update({r['source']:r['heard'] for r in map(json.loads,more.read_text().splitlines()) if r['voice']=='slt'})
    with sync_playwright() as pw:
        for case in sys.argv[1:] or ['typed_finish','typed_cancel','typed_restart','speech_cancel','speech_unclear']:
            print(json.dumps(one(pw,case,audio)),flush=True)
