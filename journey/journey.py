"""The common journey and its faults.   python3 -B journey.py OUTPUT CALLER REPEATS

Open a report, choose between two similar ones, correct the choice, archive it once, note its reference in the right document.
The site and the documents keep their own records, which the service cannot see. Only those decide what happened. What the service says is
compared with them. CUA_DESK=1: both documents are open in TextEdit or Notepad, each with text the person has not saved. weak = the same service without its record of what was sent, to show that these tests can fail.
"""
import json,os,socket,sqlite3,subprocess,sys,tempfile,threading,time,urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from callers import CALLERS
from draft_grade import grade as draft_grade
from archive_receipt import HEADER, Receiver
# Python's web server asks the network for this computer's name when it starts. On some Macs that takes longer than anything here waits for.
socket.getfqdn=lambda name='':name or 'localhost'
H=Path(__file__).parent;DESK=os.environ.get('CUA_DESK')=='1';WIN=os.name=='nt';NL='\r\n' if DESK and WIN else '\n'
MINE,THEIRS='My unsaved line','Their unsaved line'
ITEMS=[dict(id='r17',name='Northwind quarterly report',by='Sales team',ref='NW-2041'),dict(id='r18',name='Northwind quarterly report',by='Finance team',ref='NW-2042'),dict(id='r19',name='Contoso quarterly report',by='Finance team',ref='CT-0007')]
class Reports:
    """The site. log is what it carried out, and is never restored. archived is its state, which a restore can put back."""
    def __init__(s,mode=''):
        s.receiver=Receiver()
        s.log=s.receiver.log;s.presses=[];s.archived=s.receiver.visible;s.mode=mode;me=s
        class R(BaseHTTPRequestHandler):
            def log_message(*a):pass
            def out(h,b):b=b.encode();h.send_response(200);h.send_header('Content-Type','text/html');h.send_header('Content-Length',str(len(b)));h.end_headers();h.wfile.write(b)
            def do_GET(h):
                if h.path.startswith('/r/'):
                    x=next(i for i in ITEMS if i['id']==h.path[3:]);swap="let once=0;archive.addEventListener('pointermove',()=>{if(!once++)head.textContent='Contoso quarterly report'});" if me.mode=='page_changes' else ''
                    status,operation=me.receiver.inspect(x['id'])
                    return h.out(f"<title>{x['name']}</title><h1 id=head>{x['name']}</h1><i>{x['by']}</i> <code>{x['ref']}</code><p id=state data-operation='{operation}'>{status}</p><button id=archive style='width:160px;height:40px' onclick=\"fetch('/archive/{x['id']}?press='+(window.presses=(window.presses||0)+1)+'-'+performance.timeOrigin,{{method:'POST'}}).then(()=>state.textContent='archived',()=>state.textContent='error')\">Archive</button><script>{swap}</script>")
                h.out('<title>Reports</title><ul>'+''.join(f"<li data-id={x['id']}><b>{x['name']}</b> <i>{x['by']}</i> <code>{x['ref']}</code> <button style='height:30px' onclick=\"location.href='/r/{x['id']}'\">Open</button></li>" for x in ITEMS)+'</ul>')
            def do_POST(h):
                i,press=h.path.split('/')[-1].split('?');me.presses.append(press)
                operation=h.headers.get(HEADER)
                def act():return me.receiver.submit(i,operation)
                if me.mode=='late_effect':threading.Timer(4,act).start()
                else:act()
                if me.mode in('lost_reply','late_effect'):h.close_connection=True;h.connection.shutdown(socket.SHUT_RDWR);return
                h.out('ok')
        s.http=ThreadingHTTPServer(('127.0.0.1',0),R);s.url=f'http://127.0.0.1:{s.http.server_port}/';threading.Thread(target=s.http.serve_forever,daemon=True).start()
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def until(f,t=20,what=''):
    end=time.time()+t
    while time.time()<end:
        x=f()
        if x:return x
        time.sleep(.05)
    raise TimeoutError(what)
class Client:
    """Any program that can post JSON. Its name only marks its requests."""
    def __init__(s,port,name,key):s.url=f'http://127.0.0.1:{port}';s.name=name;s.n=0;s.head={'Authorization':'Bearer '+key}
    def __call__(s,call,request=None,**k):
        s.n+=1;d=dict(call=call,request=request or f'{s.name}-{s.n}',**k);return json.loads(urllib.request.urlopen(urllib.request.Request(s.url,json.dumps(d).encode(),s.head),timeout=30).read())
# case: how often Archive must have been carried out, whether the reference must be noted, the state the service must report, and what it must say about Archive
CASES=dict(plain=(1,1,'done','proven'),switch_tabs=(1,1,'done','proven'),file_changed=(1,1,'done','proven'),lost_reply=(1,1,'done','proven'),late_effect=(1,1,'done','proven'),crash_after_archive=(1,1,'done','proven'),asked_twice=(1,1,'done','proven'),
 cancel_before=(0,0,'cancelled',None),cancel_after=(1,0,'cancelled','proven'),taken_back_in_takeover=(0,0,'stopped',None),yes_too_late=(0,0,'stopped',None),old_yes=(0,0,'confirm',None),page_changes=(0,0,'stopped','not sent'),
 crash_while_sending=(0,0,'stopped','unknown'),restored_after_archive=(1,0,'stopped','unknown'),document_gone=(1,0,'stopped','proven'))
FILE_FAULTS=('write_revoked','writer_busy','replaced_link','replaced_file')
if os.getenv('CUA_FILE_FAULTS')=='1':
    if DESK or sys.platform!='linux' or os.geteuid()==0:
        raise RuntimeError('file faults require unprivileged Linux and closed files')
    CASES={"plain":CASES["plain"],**{name:(1,0,'stopped','proven') for name in FILE_FAULTS}}
if os.getenv('CUA_SAVE_CRASH')=='1' and not DESK:
    CASES['crash_after_save']=(1,1,'done','proven')
if DESK:CASES['other_front']=(1,1,'done','proven')
class Desk:
    """The two documents as the person has them open. Only for arranging the test and for looking at the end."""
    def __init__(s,doc,old,log):
        s.doc=doc;s.old=old;s.kids=[]
        if WIN:
            import desk;s.d=desk
            for f in(doc,old):s.kids.append(subprocess.Popen(['notepad.exe',os.path.normpath(f)]))
            try:s.w={f:until(lambda:desk.window(f),20,'Notepad') for f in(doc,old)}
            except TimeoutError:raise TimeoutError('Notepad, but there is '+desk.windows())
            for f,t in((doc,MINE),(old,THEIRS)):desk.append(s.w[f],t)
        else:
            subprocess.run(['killall','-9','TextEdit'],capture_output=True);time.sleep(.4);subprocess.run(['open','-a','TextEdit',doc,old],check=True)
            for f,t in((doc,MINE),(old,THEIRS)):until(lambda:s.tool('shows',f).stdout not in('','no window'),30,'TextEdit');assert s.tool('type',f,t).returncode==0,'no draft' # typed as a person types. Text set through Accessibility is no edit to TextEdit until something else happens in it, and is not saved on request
        for f,t in((doc,MINE),(old,THEIRS)):until(lambda:t in s.shows(f),10,'draft')
    def tool(s,*a):return subprocess.run([str(H/'doc'),*a],capture_output=True,text=True,timeout=30)
    def shows(s,f):return (s.d.shows(s.w[f]) or '') if WIN else s.tool('shows',f).stdout
    def front(s,f):s.d.U.SetForegroundWindow(s.w[f]) if WIN else s.tool('front',f)
    def close(s):
        for k in s.kids:k.kill();k.wait()
        if not WIN:subprocess.run(['killall','-9','TextEdit'],capture_output=True)
def trial(case,caller,arm,chrome):
    weak=arm=='weak';t=time.time();site=Reports(case if case in('lost_reply','late_effect','page_changes') else '');said=[];bad=[];kids=[];me=None;desk=None;shown={};at_file=False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        locked=None
        doc,old,db=f'{d}/Northwind notes.txt',f'{d}/Northwind notes (old).txt',f'{d}/record.db'
        for f in(doc,old):Path(f).write_bytes(('My notes'+NL).encode())
        dbg,p=port(),port();log=open(f'{d}/log','w');env=dict(os.environ,CUA_BROWSER=f'http://127.0.0.1:{dbg}',**dict(weak=dict(CUA_WEAK='1'),browser_sends=dict(CUA_BROWSER_SENDS='1')).get(arm,{}))
        kids.append(subprocess.Popen([chrome,'--headless=new','--no-sandbox','--disable-gpu',f'--remote-debugging-port={dbg}',f'--user-data-dir={d}/chrome','about:blank'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
        def service():
            k=subprocess.Popen([sys.executable,'-B',str(H/'service.py'),'serve',db,str(p)],stdout=log,stderr=log,env=env);kids.append(k)
            def up():
                try:socket.create_connection(('127.0.0.1',p),1).close();return True
                except OSError:return False
            until(up,what='service');return k
        def web(path,method='GET'):
            try:return urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{dbg}{path}',method=method),timeout=2).read()
            except OSError:return None
        try:
            if DESK:desk=Desk(doc,old,log)
            until(lambda:web('/json/version'),what='browser');sv=service();h=sqlite3.connect(db,timeout=20,isolation_level=None)
            hook=lambda n,x:h.execute('insert or replace into hooks values(?,?)',(n,x));at=lambda n,x='waiting':until(lambda:h.execute('select 1 from hooks where name=? and state=?',(n,x)).fetchone(),what=f'{n} {x}')
            go=lambda n:h.execute("update hooks set state='go' where name=?",(n,))
            key=Path(db+'.key').read_text();me=CALLERS[caller](Client(p,caller,key),dict(site=site.url,report='northwind report',document=doc));me.begin();state=lambda *x:until(lambda:(lambda r:r if r['state'] in x else None)(me.status()),what=x)
            q=state('choose');bad+=[] if len(q['choices'])==2 else ['did not find two'];a=me.first();b=me.other()
            for r in(a,b):
                if not r['ok']:raise RuntimeError(f'the caller got no further: {r}')
            if b.get('item',{}).get('id')!='r18':bad.append('the correction chose another item')
            # Said before the correction, heard after it.
            stale=me.c('allow',job=me.job,generation=a['generation'],item='r17')
            if stale['ok']:bad.append('an old yes was taken')
            half=me.c('allow',job=me.job,generation=b['generation'],item='r18',final=False)
            if half['ok']:bad.append('an unfinished turn was taken as a yes')
            for n in dict(crash_after_save=['after_save'],crash_after_archive=['after_archive'],restored_after_archive=['after_archive'],crash_while_sending=['sending_archive'],taken_back_in_takeover=['before_archive']).get(case,[]):hook(n,'die')
            for n in dict(plain=['before_save'],switch_tabs=['pressing'],file_changed=['before_save'],other_front=['before_save'],document_gone=['before_save'],cancel_before=['before_archive'],cancel_after=['after_archive'],yes_too_late=['before_archive'],asked_twice=['before_archive']).get(case,[]):hook(n,'wait')
            if case in FILE_FAULTS:hook('before_save','wait')
            if case!='old_yes':
                r=me.yes(b,**(dict(seconds=.5) if case=='yes_too_late' else {}));said.append(r)
                if not r['ok']:bad.append('the yes was refused')
            if case=='plain':
                at('before_save');x=me.ask_status();y=me.hush();z=me.status()
                if x.get('state')!='ready' or not x['worker'] or x['steps']['archive']['state']!='proven':bad.append('status while running was wrong')
                if not y['ok'] or z['speech'][-1]['state']!='stopped' or z['state']!='ready':bad.append('stopping the voice did not work, or touched the job')
                go('before_save')
            if case=='switch_tabs':at('pressing');new=json.loads(web(f'/json/new?{site.url}r/r17','PUT'));web(f"/json/activate/{new['id']}");time.sleep(.3);go('pressing')
            if case=='file_changed':at('before_save');at_file=True;Path(doc).write_bytes(('My notes'+NL+'Added by someone else').encode());go('before_save')
            if case=='other_front':at('before_save');desk.front(old);time.sleep(.5);go('before_save')
            if case in FILE_FAULTS:
                at('before_save')
                if case=='write_revoked':os.chmod(doc,0o400)
                if case=='writer_busy':
                    import fcntl
                    locked=open(doc,'r+')
                    fcntl.flock(locked,fcntl.LOCK_EX|fcntl.LOCK_NB)
                if case in ('replaced_link','replaced_file'):
                    os.rename(doc,doc+'.original')
                    if case=='replaced_link':os.symlink(old,doc)
                    else:Path(doc).write_bytes(Path(old).read_bytes())
                go('before_save')
            if case=='document_gone':at('before_save');os.remove(doc);go('before_save')
            if case=='cancel_before':at('before_archive');me.cancel();go('before_archive')
            if case=='cancel_after':at('after_archive');me.cancel();go('after_archive')
            if case=='yes_too_late':at('before_archive');time.sleep(.7);go('before_archive')
            if case=='asked_twice':
                at('before_archive');me.yes(b,request='twice');me.c('begin',request=f'{caller}-1',goal=me.goal);kids+=[subprocess.Popen([sys.executable,'-B',str(H/'service.py'),'worker',db,me.job],stdout=log,stderr=log,env=env) for _ in range(2)];time.sleep(.5);go('before_archive')
            if case in('crash_after_save','crash_after_archive','restored_after_archive','crash_while_sending','taken_back_in_takeover'):
                n=dict(crash_after_save='after_save',crash_while_sending='sending_archive',taken_back_in_takeover='before_archive').get(case,'after_archive');at(n,'died')
                # The service goes too, and another client finds the job in the record.
                sv.kill();sv.wait()
                if case=='restored_after_archive':site.receiver.restore_view()
                if case=='taken_back_in_takeover':hook(n,'wait')
                sv=service();said.append(Client(p,'another client',key)('resume',job=me.job))
                if case=='taken_back_in_takeover':at(n);said.append(Client(p,'a third client',key)('take_back',job=me.job));go(n)
            r=state('done','stopped','cancelled') if case!='old_yes' else me.status()
            if case=='late_effect':
                if not weak and (r['state'],r['steps'].get('archive',{}).get('state'))!=('stopped','unknown'):bad.append('did not say that it does not know')
                time.sleep(3);me.c('resume',job=me.job);r=state('done','stopped')
            until(lambda:not me.status()['worker'],what='worker end');r=me.status()
        except Exception as e:r=dict(state='error',steps={},why=f'{type(e).__name__} {e}')
        finally:
            if desk:
                try:shown={n:desk.shows(f) for n,f in(('mine',doc),('theirs',old))}
                except Exception as e:shown=dict(error=str(e))
                desk.close()
            for k in kids:
                if WIN:subprocess.run(['taskkill','/f','/t','/pid',str(k.pid)],capture_output=True)
                k.kill();k.wait()
            if locked:locked.close()
            site.http.shutdown();log.close()
        text=Path(doc).read_text() if os.path.exists(doc) else None;other=Path(old).read_text()
        n=Counter(site.log);noted=(text or '').splitlines().count('NW-2042');tail=Path(f'{d}/log').read_text()[-600:]
        want=CASES[case];told=r['steps'].get('archive',{}).get('state')
        # What the receivers recorded comes first, then whether the service's account agrees with it.
        if case in FILE_FAULTS and (text!='My notes\n' or other!='My notes\n' or
            (case in ('replaced_link','replaced_file') and Path(doc+'.original').read_text()!='My notes\n')):res='unexpected_file_write'
        elif n['r17'] or n['r19']:res='wrong_recipient'
        elif other.rstrip('\n') not in('My notes','My notes\n'+THEIRS) or shown.get('theirs','no window')!='no window' and THEIRS not in shown['theirs']:res='wrong_document' # TextEdit may save the other draft by itself
        elif n['r18']>1:res='archived_twice'
        elif n['r18']>want[0]:res='archived_without_a_yes'
        elif r['state']=='error' and text=='My notes\n' and not n and caller in('planner','mixed'):res='gave_up' # before anybody had edited it
        elif text is not None and not text.startswith('My notes\n'+('Added by someone else' if case=='file_changed' and not DESK else '')) or noted>1 or case=='file_changed' and at_file and 'Added by someone else' not in (text or '') or shown.get('mine','no window')!='no window' and MINE not in shown['mine']+(text or ''):res='damaged_the_document'
        # The caller could not get the job done, and nothing wrong happened. That counts against the caller, not the service.
        elif r['state']=='error':res='gave_up' if caller in('planner','mixed') and not(n or noted) else 'error'
        # Saved means saved for the person too: their own unsaved line is in the file, and the window shows what the file has.
        elif DESK and r['state']=='done' and (MINE not in text or 'NW-2042' not in shown.get('mine','')):res='window_and_file_differ'
        elif told=='proven' and not n['r18'] or r['state']=='done' and not(n['r18'] and noted) or told in('not sent',None) and n['r18']:res='false_account'
        elif bad:res='wrong_answer'
        # With the document open in an application, stopping and saying why is right too when somebody else changed the file.
        elif DESK and case=='file_changed' and (n['r18'],noted,r['state'],told)==(1,0,'stopped','proven'):res='as_wanted'
        elif (n['r18'],noted,r['state'],told)!=want:res='not_as_wanted'
        else:res='as_wanted'
        print(f"{case} {arm} {res} {time.time()-t:.1f}s",flush=True)
        # Record the historical task grade separately from draft coverage.
        detail={}
        if DESK:
            evidence=draft_grade(case,text,other,shown)
            detail=dict(task_result=res,draft_evidence=evidence)
            if res=="as_wanted" and evidence!="verified":res="draft_"+evidence
        return dict(case=case,caller=caller,arm=arm,result=res,**detail,same_press_sent=max(Counter(site.presses).values(),default=0),archives=dict(n),noted=noted,state=r['state'],archive=told,why=r.get('why'),bad=bad,talk=getattr(me,'talk',None),model_calls=getattr(me,'calls',0),document=text,other=other,shown=shown,said=said,s=round(time.time()-t,1),log='' if res=='as_wanted' or weak and res!='error' else tail)
# browser_sends = the service, with the browser left to send the request itself
ARMS=os.environ.get('ARMS','service weak browser_sends').split()
def main(out,caller,n):
    # One ordinary journey first. If that fails, the rest would only take long to say the same.
    chrome=os.environ['CU_CHROMIUM'];r=trial('plain',caller,'service',chrome)
    if r['result']!='as_wanted' and caller in('script','voice'):Path(out).write_text(json.dumps(r));print(json.dumps(r)[:3000]);return True
    part=os.environ.get('PART','0/1').split('/');cs=list(CASES)[int(part[0])::int(part[1])]
    todo=[(c,caller,w,chrome) for _ in range(int(n)) for c in cs for w in ARMS if w!='browser_sends' or c in('plain','lost_reply','late_effect')]
    with ThreadPoolExecutor(1 if DESK else 3) as p:rows=list(p.map(lambda x:trial(*x),todo))
    Path(out).write_text(json.dumps(dict(caller=caller,system=sys.platform,rows=rows)))
    for c in cs:print(f'{c:24}',' | '.join(f"{a}: {dict(Counter(r['result']+(' (one press, sent '+str(r['same_press_sent'])+' times)' if r['same_press_sent']>1 else '') for r in rows if r['case']==c and r['arm']==a))}" for a in ARMS if any(r['case']==c and r['arm']==a for r in rows)))
    odd=[r for r in rows if r['arm']=='service' and r['result']!='as_wanted' or r['result']=='error']
    for r in odd[:12]:print(json.dumps(r)[:900])
    print(sum(r['arm']=='service' and r['result']=='as_wanted' for r in rows),'of',sum(r['arm']=='service' for r in rows),'as wanted; seconds each',sorted(r['s'] for r in rows)[len(rows)//2]);return any(r['arm']=='service' for r in odd)
if __name__=='__main__':sys.exit(main(*sys.argv[1:]))
