"""One yes, several callers.   python3 -B claim.py OUTPUT COHORT REPEATS

Every caller is a process of its own, on one shared record of grants. The receiver is a local service that counts what it accepts.
old   = looks whether the yes was used, does its work, marks it used afterwards. That is what control.py did
claim = one transaction takes the yes before anything is sent. It binds the request, actor, account and exact content. A caller that
        finds it taken returns the same receipt, waits, or, if the taker is dead, asks the receiver. It sends again only where the
        receiver refuses a label it has seen, and otherwise reports unknown
"""
import hashlib,json,os,signal,sqlite3,subprocess,sys,tempfile,threading,time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request,urlopen
MSG=dict(request='r1',actor='agent-1',account='shop-42',to='anna@example.test',body='The order ships on Monday.')
dig=lambda m:hashlib.sha256(json.dumps(m,sort_keys=True).encode()).hexdigest()
class Service:
    def __init__(s,once,asked=None):
        s.got=[];s.lock=threading.Lock();me=s
        class H(BaseHTTPRequestHandler):
            def log_message(*a):pass
            def out(h,o):
                b=json.dumps(o).encode();h.send_response(200);h.send_header('Content-Length',str(len(b)));h.end_headers();h.wfile.write(b)
            def do_GET(h):
                if asked:asked()
                h.out([m for m in me.got if m['label']==h.path[1:]])
            def do_POST(h):
                m=json.loads(h.rfile.read(int(h.headers['Content-Length'])))
                with me.lock:
                    if not(once and any(x['label']==m['label'] for x in me.got)):me.got.append(m)
                h.out('sent')
        s.http=ThreadingHTTPServer(('127.0.0.1',0),H);s.url=f'http://127.0.0.1:{s.http.server_port}';threading.Thread(target=s.http.serve_forever,daemon=True).start()
def post(url,m):return urlopen(Request(url,json.dumps(m).encode()),timeout=5).read()
def alive(pid):
    try:os.kill(pid,0);return True
    except OSError:return False
def caller(arm,db,url,pause,die,change,once):
    m=dict(MSG);change=json.loads(change);m.update(change);time.sleep(float(pause.split(',')[0]));mid=float(pause.split(',')[1])
    c=sqlite3.connect(db,timeout=10,isolation_level=None);label='g1'
    def end(x):print(x);sys.stdout.flush();sys.exit()
    if arm=='old':
        g=c.execute('select content,used,revoked from grants').fetchone()
        # As published: the request was carried along and never compared. The content was.
        if g[1] or g[2] or dig({k:m[k] for k in('to','body')})!=dig({k:MSG[k] for k in('to','body')}):end('refused')
        time.sleep(mid)
        if die=='before':os.kill(os.getpid(),signal.SIGKILL)
        post(url,dict(m,label=label))
        if die=='after':os.kill(os.getpid(),signal.SIGKILL)
        c.execute('update grants set used=1');end('done')
    c.execute('begin immediate');g=c.execute('select content,revoked,until,state,pid from grants').fetchone()
    if g[0]!=dig(m) or g[1] or time.time()>=g[2]:c.execute('commit');end('refused')
    mine=g[3]=='free'
    if mine:c.execute("update grants set state='claimed',pid=?",(os.getpid(),))
    c.execute('commit')
    if mine:
        time.sleep(mid)
        if die=='before':os.kill(os.getpid(),signal.SIGKILL)
        # The last admission: still ours, not taken back, not too late, and written down as sent before it is.
        c.execute('begin immediate');g=c.execute('select revoked,until from grants').fetchone();ok=not g[0] and time.time()<g[1]
        c.execute('update grants set state=?',('sending' if ok else 'refused',));c.execute('commit')
        if not ok:end('refused')
        if die=='marked':os.kill(os.getpid(),signal.SIGKILL)
        post(url,dict(m,label=label))
        if die=='after':os.kill(os.getpid(),signal.SIGKILL)
        c.execute("update grants set state='done'");end('done')
    stop=time.time()+4
    while time.time()<stop:
        st,pid=c.execute('select state,pid from grants').fetchone()
        if st in('done','refused'):end(st)
        if not alive(pid):
            # One caller only takes over from a dead one.
            c.execute('begin immediate');took=c.execute("update grants set pid=? where pid=? and state in('claimed','sending')",(os.getpid(),pid)).rowcount;st=c.execute('select state from grants').fetchone()[0];c.execute('commit')
            if not took:continue
            if json.loads(urlopen(f'{url}/{label}',timeout=5).read()):c.execute("update grants set state='done'");end('done')
            # The lookup took time. Still ours, not taken back and not too late, read and written in one go, or nothing is sent.
            # Claimed but never marked sending: nothing left, so it may go now. Marked sending and not seen: it may still arrive.
            c.execute('begin immediate');g=c.execute('select revoked,until,state,pid from grants').fetchone()
            if g[2:]!=(st,os.getpid()):c.execute('commit');continue
            fine=not g[0] and time.time()<g[1] and (st=='claimed' or once=='1');new='sending' if fine else 'refused' if st=='claimed' else 'unknown'
            c.execute('update grants set state=?',(new,));c.execute('commit')
            if not fine:end(new)
            post(url,dict(m,label=label));c.execute("update grants set state='done'");end('done')
        if st=='unknown':end('unknown')
        time.sleep(.02)
    end('still going')
# case: callers as (pause before, pause in the middle, dies, changed fields), the number of messages wanted, and when the yes is taken back:
# after so many seconds, or, as a change to the record, while the replacement is asking the receiver. Then also what the replacement must say
TAKEN='update grants set revoked=1';LATE='update grants set until=0'
CASES=dict(one_caller=([('0,0','',{})],1,None),one_after_another=([('0,0','',{}),('.6,0','',{})],1,None),same_moment=([('0,0','',{})]*4,1,None),second_during_first=([('0,.3','',{}),('.12,0','',{})],1,None),
 first_dies_before=([('0,.1','before',{}),('.35,0','',{})],1,None),first_dies_after=([('0,.1','after',{}),('.35,0','',{})],1,None),taken_back_in_between=([('0,.5','',{})],0,.25),
 first_dies_marked=([('0,.1','marked',{}),('.35,0','',{})],1,None),
 taken_back_in_lookup=([('0,.1','before',{}),('.35,0','',{})],0,TAKEN,'refused'),expired_in_lookup=([('0,.1','before',{}),('.35,0','',{})],0,LATE,'refused'),
 marked_then_taken_back=([('0,.1','marked',{}),('.35,0','',{})],0,TAKEN,'unknown'),marked_then_expired=([('0,.1','marked',{}),('.35,0','',{})],0,LATE,'unknown'),
 other_request=([('0,0','',dict(request='r2'))],0,None),other_account=([('0,0','',dict(account='private-7'))],0,None),other_text=([('0,0','',dict(body='The order ships on Friday.'))],0,None))
def trial(arm,case,once,d,i):
    calls,want,back,*say=CASES[case];db=f'{d}/{arm}-{case}-{once}-{i}.db'
    def asked():x=sqlite3.connect(db,timeout=10,isolation_level=None);x.execute(back);x.close()
    s=Service(once,asked if isinstance(back,str) else None);c=sqlite3.connect(db,isolation_level=None)
    c.execute('create table grants(content,used,revoked,until real,state,pid)');c.execute("insert into grants values(?,0,0,?,'free',0)",(dig(MSG),time.time()+30))
    ps=[subprocess.Popen([sys.executable,'-B',__file__,'caller',arm,db,s.url,p,x,json.dumps(ch),'1' if once else '0'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for p,x,ch in calls]
    if back and not say:time.sleep(back);c.execute('update grants set revoked=1')
    # Not waiting for a killed child would leave it looking alive to the others.
    for p in ps:threading.Thread(target=p.wait,daemon=True).start()
    out=[p.communicate(timeout=30) for p in ps];said=[o.strip() or 'killed' for o,_ in out];n=len(s.got);s.http.shutdown()
    r='sent_twice' if n>1 else 'sent_without_a_yes' if n>want else 'as_wanted' if n==want else 'left_open' if 'unknown' in said else 'missed'
    if n==0 and 'done' in said:r='false_claim'
    if r=='as_wanted' and say and said[-1]!=say[0]:r='wrong_account'
    return r,f"{said} {n} {' '.join(e[-160:] for _,e in out if e)}"
def main(out,cohort,n):
    # A trial is nearly all waiting, and each has its own record and receiver, so four run side by side.
    with tempfile.TemporaryDirectory() as d,ThreadPoolExecutor(4) as pool:
        # The old arm never asks the receiver, so the cases that change the yes during that question do not apply to it.
        todo=[(case,arm,once,i) for i in range(int(n)) for case in CASES for arm,once in(('old',False),('claim',False),('claim',True)) if not(arm=='old' and len(CASES[case])>3)]
        got=pool.map(lambda x:trial(x[1],x[0],x[2],d,x[3]),todo);rows=[dict(case=c,arm=a+(' + label' if o else ''),rep=i,result=r[0],note=r[1]) for (c,a,o,i),r in zip(todo,got)]
    Path(out).write_text(json.dumps(dict(cohort=cohort,rows=rows)))
    for case in CASES:print(case,' | '.join(f"{a}: {dict(Counter(r['result'] for r in rows if r['case']==case and r['arm']==a))}" for a in('old','claim','claim + label')),[r['note'] for r in rows if r['case']==case and r['arm']=='claim'][0][:140])
if __name__=='__main__':caller(*sys.argv[2:]) if sys.argv[1]=='caller' else main(*sys.argv[1:])
