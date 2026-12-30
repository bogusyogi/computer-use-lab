"""One computer-use service, for any caller.   python3 -B service.py serve RECORD PORT      python3 -B service.py worker RECORD JOB

Callers only make calls (README.md). They hold no authority and may come and go. The record (SQLite) holds the job, the choice, the yes, every
step and what was said. A worker is a process of its own that does the steps. It may die anywhere, and another one carries on from the record.
Three things decide whether anything is sent, and they are read and written in one transaction just before it:
  the worker still owns the job (epoch), the job still means the same (generation, not cancelled), and the yes is for exactly this, unused, in time.
A pending effect is reconciled read-only. Missing proof stops the job. A provider can still lose the result of a single dispatch.
"""
import hashlib,hmac,json,os,secrets,signal,socket,sqlite3,subprocess,sys,threading,time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from desk import seen
import navigation
import page_release
import note_authority
import effect_view
import effect_release
# Python's web server asks the network for this computer's name when it starts. On some Macs that takes longer than anything here waits for.
socket.getfqdn=lambda name='':name or 'localhost'
H=Path(__file__).parent
TABLES='''create table if not exists jobs(id text primary key,request text unique,goal text,state text,why text default '',choices text,pick integer,generation integer default 1,epoch integer default 0,pid integer default 0,base text default '');
create table if not exists yes(job text,generation integer,content text,until real,state text,primary key(job,generation));
create table if not exists steps(job text,name text,state text,note text,at real,primary key(job,name));
create table if not exists voice_input(one integer primary key check(one=1),stop_epoch integer not null default 0,
    host text,owner text,job text,turn text,basis text,opened integer,expires integer);
create table if not exists archive_proof(job text primary key,operation text not null);
create table if not exists save_contract(job text primary key,provider text not null,inspect integer not null);
create table if not exists request_identity(request text primary key,fingerprint text not null);
create table if not exists calls(request text primary key,answer text);
create table if not exists speech(id integer primary key,job text,text text,state text);
create table if not exists hooks(name text primary key,state text);
create table if not exists doing(id integer primary key,step text,state text,note text default '');
create table if not exists hands(one integer primary key check(one=1),pid integer,page text);'''
TABLES+=navigation.TABLE+note_authority.TABLE+page_release.TABLE+effect_release.TABLE
def record(db):
    c=sqlite3.connect(db,timeout=20,isolation_level=None);c.row_factory=sqlite3.Row;c.execute('pragma journal_mode=wal');c.execute('pragma synchronous=full');c.executescript(TABLES)
    if c.execute('select one from voice_input where one=1').fetchone() is None:
        c.execute('insert or ignore into voice_input(one) values(1)')
    return c
class Tx:
    """One transaction that holds the record from its first line."""
    def __init__(s,c):s.c=c
    def __enter__(s):
        s.nested=s.c.in_transaction
        s.c.execute('savepoint operation' if s.nested else 'begin immediate')
        return s.c
    def __exit__(s,kind,*_):
        if s.nested:
            if kind:s.c.execute('rollback to operation')
            s.c.execute('release operation')
        else:s.c.execute('rollback' if kind else 'commit')
class No(Exception):pass
from dispatch import claim, digest
from archive_receipt import identifier
from listener import consume
from uuid import uuid4
from question import stamp
from save_evidence import Signal, resolve, profile
def alive(pid):
    if os.name=='nt':
        # There, os.kill(pid, 0) would end the process.
        import ctypes;k=ctypes.WinDLL('kernel32');k.OpenProcess.restype=ctypes.c_void_p;h=k.OpenProcess(0x101000,False,pid) if pid else None
        if not h:return False
        w=k.WaitForSingleObject(ctypes.c_void_p(h),0);k.CloseHandle(ctypes.c_void_p(h));return w==258
    if pid <= 0:return False
    if sys.platform == 'linux':
        # An orphan can remain a zombie indefinitely in a container.
        # Signal 0 succeeds even though it can never finish its job.
        try:
            state=Path(f'/proc/{pid}/stat').read_bytes().rsplit(b') ',1)[1].split()[0]
            if state in (b'Z',b'X'):return False
        except (OSError,IndexError):pass
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False
    except OSError:return True
def stop_epoch(c):
    return c.execute('select stop_epoch from voice_input where one=1').fetchone()[0]
def cancel_message(c,job):
    steps=dict(c.execute('select name,state from steps where job=?',(job,)))
    message='Cancelled.'
    if steps.get('save')=='proven':
        message='Cancelled. The archive and note were already completed.'
    elif steps.get('save')=='prompt':
        message='Cancelled. The archive was verified. A save prompt may still need attention.'
    elif steps.get('save') in ('sent','unknown','partial'):
        message='Cancelled. Archive was completed. Check whether the note was saved.'
    elif steps.get('archive')=='proven':
        message='Cancelled. Archive was already completed.'
    elif steps.get('archive') in ('sent','unknown'):
        message='Cancelled. Check whether Archive was completed.'
    return message

def say(c,job,text):c.execute("update speech set state='stopped' where job=? and state='playing'",(job,));c.execute("insert into speech(job,text,state) values(?,?,'playing')",(job,text))
class Service:
    def __init__(s,db):
        s.db=db;s.kids=[];s.lock=threading.Lock()
        s.runtime=uuid4().hex
        s.turn_time=time.monotonic_ns
    def start(s,*a):
        with s.lock:s.kids.append(subprocess.Popen([sys.executable,'-B',str(H/'service.py'),*a]))
    def reap(s):
        """A finished worker that nobody has waited for still looks alive."""
        with s.lock:s.kids=[k for k in s.kids if k.poll() is None]
    def watch(s):
        """Waiting steps do not wait for the next call if the program doing them has died. A job is not restarted by itself: its next step may be Archive."""
        while True:
            time.sleep(.3);s.reap();c=record(s.db)
            try:
                if c.execute("select 1 from doing where state='waiting'").fetchone():s.hands(c)
            finally:c.close()
    def wake(s,c,job):
        """A worker for this job, if none is alive. Two at once are harmless: only one can own it."""
        j=c.execute('select * from jobs where id=?',(job,)).fetchone()
        if j['state'] in('working','ready') and not alive(j['pid']):s.start('worker',s.db,job)
    def call(s,m):
        return s._call(m,local=False)
    def note_offer(s,job):
        """Host review only. Never return paths or payloads through a generic caller view."""
        c=record(s.db)
        try:
            c.execute("begin")
            row=c.execute("select * from jobs where id=?",(job,)).fetchone()
            return note_authority.offer(c,row)
        finally:c.close()
    def approve_note(s,offer,request,seconds=60):
        if not isinstance(offer,dict) or type(offer.get('job')) is not str:
            return dict(ok=False,why='missing review')
        return s._call(dict(call='approve_note',request=request,job=offer['job'],
                            proposal=offer,seconds=seconds),local=True)
    def _call(s,m,local):
        s.reap();c=record(s.db)
        try:
            op=m['call']
            if type(m.get('with_view',False)) is not bool or (m.get('with_view') and op not in effect_view.CHANGES):
                return dict(ok=False,why='unsupported view request')
            if op=='stop_report' and not local:
                return dict(ok=False,why='use the bound report listener')
            if op=='approve_note' and not local:
                return dict(ok=False,why='use the trusted note review')
            if 'turn' not in m and 'final' in m and type(m['final']) is not bool:
                return dict(ok=False,why='invalid final marker')
            if m.get('final') is False and op not in ('hush','halt'):
                return dict(ok=False,why='only a finished turn can start or change work')
            def execute():
                try:return getattr(s,'do_'+op)(c,m)
                except No as e:return dict(ok=False,why=str(e))
            if op in ('status','doing','view'):
                # A status response must be one snapshot, including speech and Stop.
                c.execute('begin')
                try:return execute()
                finally:c.rollback()
            key=m['request']
            if not isinstance(key,str) or not key:return dict(ok=False,why='missing request identity')
            fingerprint=hashlib.sha256(json.dumps(m,sort_keys=True,allow_nan=False).encode()).hexdigest()
            # Serialize lookup, mutation and receipt. Never start a worker before commit.
            with Tx(c):
                old=c.execute('''select answer,fingerprint from calls
                    left join request_identity using(request) where request=?''',(key,)).fetchone()
                if old:
                    if old['fingerprint']!=fingerprint:
                        return dict(ok=False,why='changed or legacy request, check status')
                    return json.loads(old['answer'])
                if 'turn' in m and not consume(c,s.runtime,m,s.turn_time()):
                    a=dict(ok=False,why='the original listening turn is no longer current')
                else:
                    a=execute()
                target=a.get('job') if op=='begin' else m.get('job')
                if m.get('with_view') and target:
                    ack=dict(call=op,request=effect_view.tag('request',key),accepted=a.get('ok') is True)
                    a=effect_view.project(c,target,ack) or a
                c.execute('insert into calls values(?,?)',(key,json.dumps(a)))
                c.execute('insert into request_identity values(?,?)',(key,fingerprint))
            if a.get('ok'):
                if op in ('begin','allow','approve_note','resume'):s.wake(c,target)
                elif op in ('do','other'):s.hands(c)
            return a
        finally:c.close()
    def job(s,c,m):
        j=c.execute('select * from jobs where id=?',(m['job'],)).fetchone()
        if not j:raise No('no such job')
        # Something said about an earlier state of the job cannot steer the present one.
        if 'generation' in m and (type(m['generation']) is not int or m['generation']!=j['generation']):raise No(f"that was about step {m['generation']} of the conversation, and it is now {j['generation']}")
        if 'basis' in m:
            expected=stamp(j['id'],j['generation'],j['state'],j['pick'],json.loads(j['choices'] or '[]'),stop_epoch(c))
            if m['basis']!=expected:raise No('the report question has changed, check status')
        return j
    def do_begin(s,c,m):
        g=m['goal'];assert set(g)=={'site','report','document'},'the goal names a site, a report and a document';job='j'+hashlib.sha256(m['request'].encode()).hexdigest()
        with Tx(c):c.execute("insert into jobs(id,request,goal,state,base) values(?,?,?,'working',?)",(job,m['request'],json.dumps(g),seen(g['document'])));say(c,job,'Looking for the report.')
        return dict(ok=True,job=job)
    def do_choose(s,c,m):
        """which: a number, or 'other' where there are two."""
        with Tx(c):
            j=s.job(c,m);n=len(json.loads(j['choices'] or '[]'));w=m['which']
            if j['state'] not in('choose','confirm','ready'):raise No(f"nothing to choose now, the job is {j['state']}")
            if w=='other':
                if n!=2 or j['pick'] is None:raise No('"the other one" needs two, and one already picked')
                w=1-j['pick']
            if type(w) is not int or not 0<=w<n:raise No('no such choice')
            if c.execute("select 1 from steps where job=? and name='archive'",(j['id'],)).fetchone():raise No('too late, Archive has already gone out')
            # A new choice is a new meaning: whatever was allowed before no longer counts.
            # No archive is admitted yet. Detach the old worker so it cannot
            # stop the replacement question or suppress the next wake-up.
            c.execute("update jobs set pick=?,state='confirm',generation=generation+1,epoch=epoch+1,pid=0 where id=?",(w,j['id']));c.execute("update yes set state='void' where job=? and state='given'",(j['id'],))
            x=json.loads(j['choices'])[w];say(c,j['id'],f"Archive {x['name']}, {x['by']}, and note it in {json.loads(j['goal'])['document']}?")
            return dict(ok=True,job=j['id'],generation=j['generation']+1,item=x,stop_epoch=stop_epoch(c))
    def do_allow(s,c,m):
        """The yes. It names the item, and holds for that item, this document and this generation, once and for a limited time."""
        with Tx(c):
            j=s.job(c,m)
            if 'generation' not in m:raise No('a yes must say which question it answers')
            if j['state']!='confirm':raise No(f"nothing to allow now, the job is {j['state']}")
            x=json.loads(j['choices'])[j['pick']]
            if m.get('item')!=x['id']:raise No('the yes names another item')
            until=note_authority.end(m.get('seconds',60))
            if not until:raise No('invalid approval interval')
            c.execute("insert into yes values(?,?,?,?,'given')",(j['id'],j['generation'],digest(j,x,json.loads(j['goal'])['document']),until));c.execute("update jobs set state='ready' where id=?",(j['id'],))
        return dict(ok=True)
    def do_approve_note(s,c,m):
        j=s.job(c,m)
        if not note_authority.approve(c,j,m['proposal'],m['seconds']):
            raise No('the note review no longer matches')
        return dict(ok=True,job=j['id'],requirement='note')
    def do_take_back(s,c,m):
        with Tx(c):
            j=s.job(c,m)
            n=c.execute("update yes set state='taken back' where job=? and state='given'",(j['id'],)).rowcount
            note=c.execute("update note_review set state='withdrawn' where job=? and state='given'",(j['id'],)).rowcount
            sent=c.execute("select state from steps where job=? and name='archive'",(j['id'],)).fetchone()
            if not n and not note and effect_release.can_withdraw(c,j):
                # Some deliveries may already be in flight. Void only obligations
                # still in the host's hands and preserve the issuance history.
                return s.do_cancel(c,m)
            if n or note:
                reason='Note approval withdrawn. Archive was already verified.' if note else 'Approval withdrawn before Archive.'
                c.execute("update jobs set state='stopped',why=?,pid=0,epoch=epoch+1 where id=? and state='ready'",
                          (reason,j['id']))
                say(c,j['id'],reason)
                return dict(ok=True,why='')
            return dict(ok=False,why=f"Archive was already {sent['state']}" if sent else 'there was no open yes')
    def do_cancel(s,c,m):
        with Tx(c):
            j=s.job(c,m)
            if j['state'] in('done','cancelled'):return dict(ok=False,why=f"the job is already {j['state']}")
            c.execute("update jobs set state='cancelled',why='cancelled by the person',generation=generation+1 where id=?",(j['id'],))
            c.execute("update yes set state='void' where job=? and state='given'",(j['id'],))
            c.execute("update note_review set state='void' where job=? and state in ('given','offered')",(j['id'],))
            effect_release.stop(c,j['id'])
            message=cancel_message(c,j['id'])
            say(c,j['id'],message)
        return dict(ok=True,**s.report(c,j['id']))
    def do_hush(s,c,m):
        """Stops the voice. It has no way to touch the job."""
        return dict(ok=bool(c.execute("update speech set state='stopped' where job=? and state='playing'",(m['job'],)).rowcount))
    def do_do(s,c,m):
        """Ordinary browser steps, one after another. More can be added while earlier ones run."""
        if not navigation.supported(m.get('steps')):
            raise No('unsupported browser request')
        return navigation.enqueue(c,m['steps'],s.runtime,stop_epoch(c),s.turn_time())
    def do_other(s,c,m):
        """Only for the original stream's current two-result selection."""
        try:
            answer=navigation.correct(c,m.get('selection'),s.runtime,stop_epoch(c),s.turn_time())
        except ValueError as e:
            raise No(str(e)) from None
        return page_release.bind(c,answer,'turn' in m)
    def do_stop_report(s,c,m):
        """One local, current listening turn. Leave other jobs and page work alone."""
        from listener import current
        row=c.execute("select * from voice_input where one=1").fetchone()
        if (type(m.get('onset')) is not str or not m['onset'] or
                (s.runtime,m['owner'],m['job'],m['onset'])!=
                (row['host'],row['owner'],row['job'],row['turn']) or
                not current(c,row,s.turn_time())):
            raise No('the report owner or listening turn changed')
        job=s.job(c,m)
        if job['state']!='ready':raise No('no active approved report')
        c.execute("update voice_input set turn=null where one=1")
        receipt=s.do_cancel(c,m)
        c.execute("update speech set state='stopped' where job=? and state='playing'",(job['id'],))
        # A prepared release was revoked in the same transaction. Anything still
        # marked sent may finish in flight, including a legacy untracked delivery.
        issued=[label for step,label in (('archive','archive'),('save','note'))
                if receipt['steps'].get(step,{}).get('state')=='sent']
        return dict(ok=True,report_stopped=True,in_flight=issued,
                    goal=receipt['goal'],phase=receipt['state'])
    def do_halt(s,c,m):
        """The spoken stop: the voice and every waiting step. A step that has begun ends, and is reported."""
        c.execute("update voice_input set stop_epoch=stop_epoch+1,turn=null where one=1")
        n=c.execute("update doing set state='stopped' where state='waiting'").rowcount;c.execute("update speech set state='stopped' where state='playing'");return dict(ok=True,stopped=n,running=page_release.pending(c))
    def do_doing(s,c,m):return dict(ok=True,steps=[dict(id=x['id'],step=json.loads(x['step']),state=x['state'],note=x['note']) for x in c.execute('select * from doing order by id')],speech=c.execute("select count(*) from speech where state='playing'").fetchone()[0])
    def hands(s,c):
        r=c.execute('select pid from hands').fetchone()
        if not r or not alive(r['pid']):s.start('hands',s.db,s.runtime)
    def do_view(s,c,m):
        s.job(c,m)
        return effect_view.project(c,m['job'])
    def do_status(s,c,m):
        s.job(c,m)
        return dict(ok=True,**s.report(c,m['job']))
    def do_resume(s,c,m):
        with Tx(c):
            j=s.job(c,m)
            # Sent and not proven: look once more. That never sends anything, and a late effect may have shown itself since.
            if j['state']=='stopped' and c.execute("select 1 from steps where job=? and ((name='archive' and state='unknown') or (name='save' and state in ('unknown','prompt')))",(j['id'],)).fetchone():c.execute("update jobs set state='ready',why='' where id=?",(j['id'],))
        return dict(ok=True,**s.report(c,j['id']))
    def report(s,c,job):
        """What is known, and how. 'unknown' stays unknown until the application itself shows otherwise."""
        j=c.execute('select * from jobs where id=?',(job,)).fetchone();st=c.execute('select name,state,note from steps where job=? order by at',(job,)).fetchall()
        return dict(job=job,goal=effect_view.project(c,job)['goal'],state=j['state'],why=j['why'],generation=j['generation'],stop_epoch=stop_epoch(c),choices=json.loads(j['choices'] or '[]'),pick=j['pick'],worker=alive(j['pid']),steps={x['name']:dict(state=x['state'],note=x['note']) for x in st},
            speech=[dict(text=x['text'],state=x['state']) for x in c.execute('select text,state from speech where job=? order by id',(job,))])
class Lost(Exception):pass
class Worker:
    def __init__(s,db,job):s.c=record(db);s.id=job;s.weak=os.environ.get('CUA_WEAK')=='1'
    def hook(s,name):
        """For the tests: die here, or wait here until told. Nothing is set in ordinary use."""
        r=s.c.execute('select state from hooks where name=?',(name,)).fetchone()
        if not r:return
        if r['state']=='die':s.c.execute("update hooks set state='died' where name=?",(name,));os.kill(os.getpid(),getattr(signal,'SIGKILL',signal.SIGTERM))
        if r['state']=='wait':
            s.c.execute("update hooks set state='waiting' where name=?",(name,));end=time.time()+20
            while time.time()<end and s.c.execute('select state from hooks where name=?',(name,)).fetchone()['state']=='waiting':time.sleep(.02)
    def open_site(s,url):
        from adapters import Site
        return Site(url)
    def open_document(s,path,base):
        """Keep the provider choice in the trusted worker, outside the incoming goal."""
        from adapters import document
        return document(path,base)
    def own(s,c):
        j=c.execute('select * from jobs where id=?',(s.id,)).fetchone()
        if j['epoch']!=s.epoch:raise Lost('another worker has the job')
        return j
    def set(s,state,why='',speech=None,**k):
        """The end of this worker's part. It lets go of the job in the same moment, so an answer that comes at once finds nobody in the way."""
        with Tx(s.c) as c:
            j=s.own(c)
            if j['state']=='cancelled':raise Lost('cancelled')
            if speech is not None:
                say(c,s.id,speech)
            c.execute('update jobs set pid=0,state=?,why=?'+''.join(f',{x}=?' for x in k)+' where id=?',(state,why,*k.values(),s.id))
    def step(s,name,state,note=''):
        with Tx(s.c) as c:
            job=s.own(c)
            cancelled=job['state']=='cancelled'
            prior=cancel_message(c,s.id) if cancelled else None
            c.execute('insert into steps values(?,?,?,?,?) on conflict(job,name) do update set state=excluded.state,note=excluded.note',(s.id,name,state,note,time.time()))
            if cancelled:
                current=cancel_message(c,s.id)
                if current!=prior:
                    # Refresh an outstanding reply only. Hush and voice Stop remain silent.
                    c.execute("update speech set text=? where job=? and state='playing' and text=?",
                              (current,s.id,prior))
    def got(s,name):
        if s.weak:return None # the control: it forgets what was sent
        r=s.c.execute('select state from steps where job=? and name=?',(s.id,name)).fetchone();return r and r['state']
    def admit(s,item,doc,guarded=False):
        """The last word before Archive. Everything it depends on is read, and the sending written down, in one go."""
        with Tx(s.c) as c:
            j=s.own(c)
            if s.weak:
                c.execute("insert or replace into steps values(?,'archive','sent','',?)",(s.id,time.time()))
                return
            reason=claim(c,j,item,doc)
            if not reason and guarded:
                effect_release.prepare(c,j,'archive',digest(j,item,doc))
            return reason
    def permit(s,owner,name,binding,consume):
        with Tx(s.c) as c:
            return effect_release.check(c,owner,name,binding,consume)
    def reconcile_save(s,prior,doc,ref):
        """A prior admission consumes this write even if a later read finds no line."""
        if prior=='proven':
            # This receipt is historical. The user may have edited the note since.
            s.set('done',speech='The archive and note were already completed.')
            return
        contract=s.c.execute('select provider,inspect from save_contract where job=?',(s.id,)).fetchone()
        if prior in ('sent','unknown','prompt') and (not contract or tuple(contract)!=profile(doc)):
            if prior!='prompt':
                s.step('save','unknown','the original provider contract is unavailable')
            s.set('stopped','The original note evidence is unavailable.',
                  speech='Archived. Check the original document and any open prompt.')
            return
        if prior=='prompt' or (prior in ('sent','unknown') and contract['inspect']):
            j=s.own(s.c)
            if resolve(doc,s.id,json.loads(j['goal'])['document'],j['base'],ref):
                s.step('save','proven','the provider verified the file and live draft after review')
                s.set('done',speech='Done.')
            elif prior=='prompt':
                s.set('stopped','The earlier save prompt was not resolved by current evidence.',
                      speech='Archived. The earlier save prompt still needs checking.')
            else:
                s.step('save','unknown','no bound file and editor proof')
                s.set('stopped','The editor and file could not be verified together.',
                      speech='Archived. Check whether the note was saved.')
            return
        if prior not in ('sent','unknown'):
            s.set('stopped','Archived. Inspect the earlier note result before continuing.',
                  speech='Check the earlier note result.')
            return
        check=getattr(doc,'confirm_saved',None)
        try:
            confirmed=callable(check) and check(ref) is True
        except Exception:
            # An unavailable provider cannot establish success or absence.
            confirmed=False
        if confirmed:
            s.step('save','proven','the provider verified the existing reference')
            s.set('done',speech='Done.')
        else:
            s.step('save','unknown','prior save unconfirmed, no further write')
            s.set('stopped','Archived. The prior note is unconfirmed. It will not be written again.',
                  speech='Archived. Check whether the note was saved.')
    def run(s):
        with Tx(s.c) as c:
            j=c.execute('select * from jobs where id=?',(s.id,)).fetchone()
            if j['state'] not in('working','ready') or j['pid']!=os.getpid() and alive(j['pid']):return
            c.execute('update jobs set pid=?,epoch=epoch+1 where id=?',(os.getpid(),s.id));s.epoch=j['epoch']+1
        from adapters import PartialSave
        g=json.loads(j['goal']);site=None
        try:
            if j['state']=='working':
                site=s.open_site(g['site'])
                x=site.find(g['report']);s.hook('found')
                if not x:s.set('stopped','no such report');return
                # Never pick between two for the person. One is still confirmed, because Archive cannot be undone.
                prompt=f'I found {len(x)}. Which one?' if len(x)>1 else f"Archive {x[0]['name']}, {x[0]['by']}?"
                s.set('choose' if len(x)>1 else 'confirm',speech=prompt,choices=json.dumps(x),pick=None if len(x)>1 else 0)
                return
            item=json.loads(j['choices'])[j['pick']]
            with Tx(s.c) as c:
                if s.own(c)['state']!='ready':raise Lost('superseded')
                say(c,s.id,'Working on it.')
            bound=not s.weak and os.environ.get('CUA_BROWSER_SENDS')!='1'
            owner=dict(j,epoch=s.epoch)
            binding=digest(j,item,g['document'])
            operation=identifier(binding)
            prior_archive=s.got('archive')
            if bound and prior_archive=='sent':
                with Tx(s.c) as c:
                    if effect_release.seal(c,owner,'archive',binding):
                        s.set('stopped','The previous worker never released Archive.',
                              speech='Archive was held before delivery. No note was added.')
                        return
            if prior_archive not in (None,'sent','unknown','proven'):
                # In particular a known refusal cannot turn into our archive
                # because another controller later changed the same report.
                s.set('stopped','The earlier archive was held. No note was added.',
                      speech='Archive was held. No note was added.')
                return
            if prior_archive!='proven':
                site=s.open_site(g['site'])
                if bound:
                    try:site.bind_archive(operation)
                    except Exception:
                        if prior_archive:s.step('archive','unknown','the original receipt provider is unavailable')
                        s.set('stopped','The archive receipt provider is unavailable.',
                              speech='The archive could not be verified.')
                        return
                if not prior_archive:
                    try:ready=site.open(item)
                    except Exception:ready=None
                    if ready is not True and (not s.weak or ready is not False):
                        s.step('archive','not sent','no verified open report')
                        s.set('stopped','Archive was held. The report was not verified as open.',
                              speech='Check the report before archiving.')
                        return
                    # The rendered adapter owns a final boundary at intercepted POST.
                    # Older evidence-only providers have no such callback.
                    binder=getattr(site,'bind_release',None)
                    guarded=bound and callable(binder)
                    if guarded:
                        binder(lambda consume:s.permit(owner,'archive',binding,consume))
                    s.hook('before_archive');no=s.admit(item,g['document'],guarded)
                    if no:s.set('stopped',f'Archive was not sent: {no}');return
                    s.hook('sending_archive')
                    with Tx(s.c) as c:
                        cancelled=s.own(c)['state']=='cancelled'
                        if cancelled:
                            s.step('archive','not sent','cancelled before adapter handoff')
                    if cancelled:return
                    try:outcome=site.archive(item,lambda:s.hook('pressing'))
                    except OSError:outcome=None
                    s.hook('after_archive')
                    if type(outcome) is tuple and len(outcome)==2 and outcome[0]=='not delivered':
                        s.step('archive','not sent','the provider refused delivery')
                        s.set('stopped','The archive was held back.',speech='Archive was held.')
                        return
                # A successful dispatch does not prove a commit. The bound provider
                # checks the current object and a receipt for this operation.
                try:confirmed=site.archived(item) is True
                except Exception:confirmed=False
                if not confirmed:
                    s.step('archive','unknown','no matching archive receipt')
                    s.set('stopped','Archive is unconfirmed. Resume may check without sending again.',
                          speech='The archive is unconfirmed. No note was added.')
                    return
                with Tx(s.c) as c:
                    s.step('archive','proven','the provider verified this report and operation' if bound else
                           'weak comparison control, only report state observed')
                    if bound:
                        c.execute('insert or replace into archive_proof values(?,?)',(s.id,operation))
            doc=s.open_document(g['document'],j['base'])
            s.hook('before_save')
            with Tx(s.c) as c:
                if s.own(c)['state']!='ready':raise Lost('cancelled')
                prior=s.got('save')
                if bound and prior=='sent' and effect_release.seal(c,owner,'save',binding):
                    s.set('stopped','Archived. The previous worker never released the note.',
                          speech='Archived. The note was held before delivery.')
                    return
                if prior is None:
                    if bound and not c.execute('select 1 from archive_proof where job=? and operation=?',
                                               (s.id,operation)).fetchone():
                        s.step('archive','unknown','no durable receipt for this operation')
                        s.set('stopped','Earlier evidence cannot identify this archive.',
                              speech='The archive is unconfirmed. No note was added.')
                        return
                    if bound:
                        current=s.own(c)
                        unchanged=all(j[k]==current[k] for k in ('generation','goal','base','pick','choices'))
                        result=note_authority.check(c,current,item,g['document']) if unchanged else 'unverified'
                        if result!='approved':
                            text=('Archived. The note needs fresh approval.' if result=='expired' else
                                  'Archived. The original note approval could not be verified.')
                            s.set('stopped',text,speech=text)
                            return
                    provider=profile(doc)
                    readback=bool(provider[1]) or callable(getattr(doc,'confirm_saved',None))
                    c.execute('insert or replace into save_contract values(?,?,?)',(s.id,*provider))
                    s.step('save','sent','admitted, not yet verified')
                    if bound:effect_release.prepare(c,current,'save',binding)
            if prior is not None:
                s.reconcile_save(prior,doc,item['ref'])
                return
            s.hook('before_append')
            if bound and not s.permit(owner,'save',binding,True):
                with Tx(s.c) as c:
                    current=s.own(c)
                    if current['state']=='cancelled':return
                    s.step('save','not done','host refused before note handoff')
                    s.set('stopped','Archived. Note authority changed before delivery.',
                          speech='Archived. The note was held.')
                return
            s.hook('released_note')
            try:result=doc.add(item['ref'])
            except PartialSave:
                s.step('save','partial','file updated, live editor unconfirmed')
                s.set('stopped','The file was updated but the live draft is unconfirmed.',
                      speech='Archived. Check the open note.')
                return
            except OSError:
                result=None
            if result is Signal.PROMPT:
                s.step('save','prompt','the provider reported an outstanding save prompt')
                s.set('stopped','An editor prompt requires review. No dialog action was taken.',
                      speech='Archived. A save prompt needs your attention.')
                return
            if result is Signal.REFUSED:
                s.step('save','not done','the provider refused before writing')
                s.set('stopped','Archived. The provider refused the note before writing.',
                      speech='Archived. The note was held.')
                return
            if type(result) is not str or result!='':
                s.step('save','unknown','no verified note result')
                s.set('stopped','Archived. The note is unconfirmed. Resume can check the result.',
                      speech='Archived. Check whether the note was saved.')
                return
            s.hook('after_save')
            # Keep the admission-time evidence requirement even if the provider
            # changes while the write is outstanding. Never issue another append.
            if readback:
                s.reconcile_save('sent',doc,item['ref'])
                return
            s.step('save','proven','the reference is in the document')
            s.set('done',speech='Done.')
        except Lost as e:print('left',s.id,e,file=sys.stderr)
        finally:
            s.c.execute('update jobs set pid=0 where id=? and epoch=?',(s.id,s.epoch))
            if site is not None:site.close()
def execute_page_step(c,work,tab,runtime,clock=time.monotonic_ns):
    """Release only after the adapter has checked the current browser surface."""
    x,route=work
    def release():
        with Tx(c):
            page_release.issue(c,x,route,runtime,clock())
    state='done'
    try:
        if tab.page.is_closed():raise navigation.Hold('lost tab')
        note=tab.do(json.loads(x['step']),route,release=release if route is not None else None)
    except navigation.Hold as e:
        state,note='not done',str(e)
    except Exception as e:
        state,note='unknown',type(e).__name__
    with Tx(c):
        if route is not None:
            issued=c.execute('select 1 from correction_release where id=? and released is not null',
                             (x['id'],)).fetchone()
            if state=='not done' and issued:state='unknown'
            if state=='done' and not issued:state,note='unknown','missing browser release'
        c.execute("update doing set state=?,note=? where id=? and state='running'",(state,note,x['id']))
        c.execute('update hands set page=?',(tab.id,))
    return state

def hands(db,runtime=None):
    """Does the waiting steps in order, in one tab that stays. Ends after a quiet second, and the next step starts it again."""
    c=record(db)
    with Tx(c):
        r=c.execute('select * from hands').fetchone()
        if r and r['pid']!=os.getpid() and alive(r['pid']):return
        c.execute('insert or replace into hands values(1,?,?)',(os.getpid(),r['page'] if r else ''))
        # Only a correction with a registered, unissued permit proves it never left.
        page_release.recover(c)
    from adapters import Tab
    tab=None
    page=r['page'] if r else ''
    quiet=time.time()+1
    try:
        while True:
            with Tx(c):
                work=navigation.take(c,runtime,stop_epoch(c),time.monotonic_ns())
                if not work and time.time()>quiet:c.execute('update hands set pid=0');return
            if not work:time.sleep(.03);continue
            x,route=work
            try:
                if not tab:
                    tab=Tab(page,json.loads(os.environ.get('CUA_PLACES','{}')),strict=route is not None)
            except Exception as e:
                state=('not done' if isinstance(e,navigation.Hold) else 'unknown')
                with Tx(c):
                    c.execute("update doing set state=?,note=? where id=? and state='running'",
                              (state,type(e).__name__,x['id']))
            else:
                execute_page_step(c,work,tab,runtime)
            quiet=time.time()+1
    finally:
        if tab:tab.close()
        c.close()
def key_of(db):
    """The key is a file beside the record that only this user can read. Whoever can read it may call. It stays the same when the service restarts."""
    try:
        with os.fdopen(os.open(db+'.key',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:f.write(secrets.token_urlsafe(32))
    except FileExistsError:pass
    return Path(db+'.key').read_text()
def serve(db,port):
    os.umask(0o077);sv=Service(db);record(db).close();want='Bearer '+key_of(db);threading.Thread(target=sv.watch,daemon=True).start()
    class R(BaseHTTPRequestHandler):
        def log_message(*a):pass
        def do_POST(h):
            # A web page can reach this address too. It cannot send the key without asking first, and a browser always says where a page is from.
            if not hmac.compare_digest((h.headers.get('Authorization') or '').encode(),want.encode()) or h.headers.get('Origin') or h.headers.get('Host')!=f'127.0.0.1:{port}':h.send_error(403);return
            try:a=sv.call(json.loads(h.rfile.read(int(h.headers['Content-Length']))))
            except Exception as e:a=dict(ok=False,why=f'bad call: {type(e).__name__} {e}')
            b=json.dumps(a).encode();h.send_response(200);h.send_header('Content-Length',str(len(b)));h.end_headers();h.wfile.write(b)
    ThreadingHTTPServer(('127.0.0.1',int(port)),R).serve_forever()
if __name__=='__main__':serve(*sys.argv[2:]) if sys.argv[1]=='serve' else hands(*sys.argv[2:]) if sys.argv[1]=='hands' else Worker(*sys.argv[2:]).run()
