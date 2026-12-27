"""Offline checks for the durable device. No browser, GUI or network. The editor checks run only where Neovim is installed."""
import json,os,shutil,socket,sqlite3,subprocess as sp,sys,tempfile,threading,time,unittest
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'lab/durable'
sys.path.insert(0,str(LAB))
import attention,harness,oracle
from device import Device,Hold,NotStarted,VALIDATORS
from drivers import Lane,after_send,readback
from harness import Script,grant
from ledger import Busy,Ledger,Stale
from link import service
from weakened import VARIANTS
HELD=Draft202012Validator(json.loads((ROOT/'examples/HeldEffect.schema.json').read_text()))

class Fake:
    """A receiver in memory. mode picks what one delivery does. log counts every real send."""
    source,rule,rule_rev,op,deliver_kind,impacts='fake','fake.rule','1','invoke','typed',[]
    def __init__(self,mode='applied'):
        self.mode,self.log,self.done,self.cancelled,self.wrong,self.ops=mode,[],{},set(),None,[]
        self.block,self.instance=None,'i1'
        self.restart_fences=True
    def fences(self,before,seen):return self.restart_fences and before['instance']!=seen['instance']
    def gone(self,g,before,found):return self.fences(before,self.observe(g))
    def observe(self,g):
        if self.wrong:raise Hold(self.wrong)
        return dict(subject=['x'],instance=self.instance,done=False,value=len(self.done),node=dict(role='button'))
    def deliver(self,op,g,before,timeout,allowed=None):
        if self.mode=='not_started':raise NotStarted
        self.log.append(op)
        if self.block:self.block.wait(5)
        if self.mode=='crash':raise RuntimeError('lost')
        if self.mode=='refused':return dict(state='refused',basis='receiver_refused',evidence={})
        if self.mode=='applied':self.done[op]=True
        return self.outcome(op,g,before,False)
    def outcome(self,op,g,before,cancel):
        if op in self.done:return dict(state='applied',basis='receiver_record',evidence={})
        return dict(state='unknown',basis='no_authoritative_absence',evidence={})
class Bed:
    """One device on a temporary store, driven through the public protocol only."""
    def __init__(self,driver=None,tasks=None,variant='guarded',store=None,principals=('alice','mallory'),operators=None):
        self.tmp=tempfile.TemporaryDirectory()
        self.store=store or os.path.join(self.tmp.name,'s.sqlite')
        self.driver=driver or Fake()
        self.tasks=tasks or [grant('item','fake')]
        self.grants=dict(principals={k:harness.token_hash(k) for k in principals},tasks=self.tasks,**(dict(operators=operators) if operators else {}))
        self.places={}
        self.variant=variant
        self.d=self.boot()
    def boot(self):return VARIANTS[self.variant](self.store,json.loads(json.dumps(self.grants)),dict(fake=self.driver),lambda p,t:self.places.get(p,lambda:None)())
    def reboot(self):
        self.d.close()
        self.d=self.boot()
    def script(self,who='alice',prefix='a',task=0):return Script(lambda q:self.d.call(who,q),self.tasks[task],prefix)
    def rows(self):return [tuple(r) for r in self.d.ledger.db.execute('select phase,basis from operation order by rowid')]
    def close(self):
        self.d.close()
        self.tmp.cleanup()
class Case(unittest.TestCase):
    def bed(self,*a,**k):
        b=Bed(*a,**k)
        self.addCleanup(b.close)
        return b
    def until(self,fn,limit=3):
        end=time.monotonic()+limit
        while time.monotonic()<end:
            if fn():return
            time.sleep(.01)
        self.fail('condition not reached')

class ExampleTests(unittest.TestCase):
    def test_examples_match_their_schemas(self):
        for name in ('DriverRecord','HeldEffect'):
            schema=json.loads((ROOT/f'examples/{name}.schema.json').read_text())
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema).validate(json.loads((ROOT/f'examples/{name}.json').read_text()))
    def test_demo_writes_once(self):
        r=sp.run([sys.executable,'-B',str(ROOT/'examples/durable_demo.py')],capture_output=True,text=True,timeout=30)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('writes in total 1',r.stdout)
class LedgerTests(Case):
    def ledger(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        return Ledger(d.name+'/s'),d.name+'/s'
    def test_second_owner_is_refused_until_the_first_is_gone(self):
        a,path=self.ledger()
        with self.assertRaises(Busy):Ledger(path)
        a.close()
        b=Ledger(path)
        self.assertEqual(b.generation,2)
        b.close()
    def test_old_generation_cannot_write(self):
        a,path=self.ledger()
        side=sqlite3.connect(path)
        side.execute('update meta set generation=9')
        side.commit()
        side.close()
        with self.assertRaises(Stale):
            with a.tx():pass
        a.close()
    def test_store_is_private_and_refuses_unknown_versions(self):
        a,path=self.ledger()
        self.assertEqual(os.stat(path).st_mode&0o777,0o600)
        a.db.execute('update meta set version=99')
        a.close()
        with self.assertRaises(sqlite3.DatabaseError):Ledger(path)
    def test_final_rows_cannot_be_rewritten(self):
        b=self.bed()
        s=b.script()
        s.open()
        self.assertIn('receipt',s.attempt())
        s.stop()
        db=b.d.ledger.db
        for sql in ("update operation set phase='released'","update operation set receipt='{}'","delete from operation","delete from request","delete from task","update task set revoked=0",
                    "update task set lease=0","update task set principal='mallory'","update task set expires_ms=expires_ms+1","delete from event","update event set kind='x'"):
            with self.assertRaises(sqlite3.DatabaseError,msg=sql):db.execute(sql)
    def test_clock_never_runs_backwards(self):
        a,_=self.ledger()
        with a.tx() as db:
            db.execute('update meta set clock_ms=?',(9*10**15,))
            self.assertEqual(a.now(db),9*10**15)
        a.close()

class DeviceTests(Case):
    def test_replay_returns_the_same_receipt_without_sending(self):
        b=self.bed()
        s=b.script()
        s.open()
        act=s.action(s.observe())
        one=s.send(act)
        two=b.d.call('alice',act)
        self.assertEqual(one['receipt'],two['receipt'])
        self.assertEqual(len(b.driver.log),1)
        self.assertEqual(b.d.call('alice',dict(act,deadline_ms=99))['error'],'request_id_conflict')
    def test_restart_keeps_session_spend_and_stop(self):
        b=self.bed()
        s=b.script()
        first=s.open()
        s.attempt()
        b.reboot()
        s=b.script(prefix='b')
        again=s.open()
        self.assertEqual(first['session'],again['session'])
        self.assertGreater(again['lease_epoch'],first['lease_epoch'])
        self.assertEqual(again['allowances'][0]['consumed'],1)
        self.assertEqual(s.attempt()['error'],'occupied')
        s.stop()
        b.reboot()
        s=b.script(prefix='c')
        s.open()
        self.assertEqual(s.attempt()['error'],'stopped')
        self.assertEqual(len(b.driver.log),1)
    def test_unproven_absence_stays_reserved_and_tells_the_operator(self):
        for mode in ('crash','unknown'):
            b=self.bed(Fake(mode))
            s=b.script()
            s.open()
            self.assertEqual(s.attempt()['error'],'uncertain_check_status')
            b.reboot()
            self.until(lambda:attention.held(b.store)[0]['basis']=='no_authoritative_absence')
            need,=attention.held(b.store)
            HELD.validate(need)
            self.assertEqual((need['basis'],need['intervention']),('no_authoritative_absence','inspect_target'))
            s=b.script(prefix='b')
            s.open()
            self.assertEqual(s.attempt()['error'],'occupied')
            self.assertEqual(s.status()['goal']['state'],'reconciling')
            self.assertEqual(len(b.driver.log),1)
    def test_every_basis_has_an_instruction(self):
        for basis,(step,text) in attention.NEED.items():
            HELD.validate(dict(record_version=1,operation='o',task='t',principal='p',request='r',since_ms=1,basis=basis,intervention=step,instruction=text,blocks='x',stopped=False,
                               binding=grant('item','fake')['open']['requirements'][0]['binding']))
        used=set()
        for f in ('drivers.py','geany.py','editor.py','device.py'):used|={b for b in attention.NEED if f"'{b}'" in (LAB/f).read_text()}
        self.assertEqual(used-{'not_checked'},set(attention.NEED)-{'not_checked'})   # The operator list may say it too.
    def test_only_a_withdrawn_or_refused_call_frees_the_slot(self):
        for mode,error,basis in (('not_started','not_sent','never_started'),('refused','receiver_refused','receiver_refused')):
            b=self.bed(Fake(mode))
            s=b.script()
            s.open()
            self.assertEqual(s.attempt()['error'],error)
            self.assertEqual(b.rows(),[('released',basis)])
            b.driver.mode='applied'
            self.assertIn('receipt',s.attempt())
    def test_stop_between_reservation_and_send_wins(self):
        b=self.bed()
        s=b.script()
        s.open()
        z=b.script(prefix='z')
        z.session=s.session
        b.places['reserved']=lambda:self.assertEqual(len(z.stop()['in_flight']),1)
        self.assertEqual(s.attempt()['error'],'not_sent')
        self.assertEqual(b.driver.log,[])
        self.assertEqual(b.rows(),[('released','stopped_before_send')])
    def test_stop_and_status_answer_while_the_driver_is_stuck(self):
        b=self.bed()
        b.driver.block=threading.Event()
        s=b.script()
        s.open()
        act=s.action(s.observe())
        got=[]
        t=threading.Thread(target=lambda:got.append(b.d.call('alice',act)))
        t.start()
        self.until(lambda:b.driver.log)
        z=b.script(prefix='z')
        z.session=s.session
        t0=time.monotonic()
        self.assertEqual(z.status(act['request_id'])['phase'],'dispatching')
        self.assertEqual(z.stop()['release'],'pending')
        self.assertLess(time.monotonic()-t0,1)
        b.driver.block.set()
        t.join(5)
        self.assertEqual(got[0]['receipt']['goal']['state'],'stopped')
        self.assertEqual(got[0]['next_view'],dict(state='unavailable',reason='stopped'))
    def test_foreign_principal_cannot_use_a_leaked_session(self):
        b=self.bed()
        s=b.script()
        s.open()
        act=s.action(s.observe())
        m=b.script('mallory','m')
        self.assertEqual(m.open()['error'],'scope')
        m.session=s.session
        for r in (m.send(act),m.status(),m.stop(),b.d.call(None,act)):self.assertEqual(r['error'],'scope')
        self.assertEqual(b.driver.log,[])
    def test_two_tasks_cannot_spend_one_effect(self):
        b=self.bed(Fake('unknown'),[grant('item','fake',task='one'),grant('item','fake',task='two')])
        for i,want in ((0,'uncertain_check_status'),(1,'occupied')):
            s=b.script(prefix=str(i),task=i)
            s.open()
            self.assertEqual(s.attempt()['error'],want)
        self.assertEqual(len(b.driver.log),1)
    def test_changed_grant_ends_a_live_session_but_not_stop(self):
        b=self.bed(Fake('unknown'))
        s=b.script()
        s.open()
        s.attempt()
        b.grants['tasks'][0]['exclusive']=False
        b.reboot()
        z=b.script(prefix='z')
        z.session=s.session
        self.assertEqual(z.observe()['error'],'grant_changed')
        self.until(lambda:attention.held(b.store)[0]['basis']=='grant_changed')
        self.assertTrue(z.stop()['queue_blocked'])
    def test_mismatched_target_is_named_and_not_written(self):
        b=self.bed()
        s=b.script()
        s.open()
        act=s.action(s.observe())
        b.driver.wrong='revision'
        self.assertEqual(s.send(act)['error'],'held_revision')
        self.assertEqual(b.driver.log,[])
    def test_unsupported_grants_do_not_load(self):
        g=grant('item','fake')
        g['open']['requirements'][0]['limit']=2
        with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):Device(d+'/s',dict(principals={},tasks=[g]),{})
    def test_malformed_and_expired_requests_do_nothing(self):
        b=self.bed(tasks=[grant('item','fake',wall=1)])
        self.assertEqual(b.d.call('alice',[])['error'],'malformed')
        s=b.script()
        s.open()
        time.sleep(.01)
        self.assertEqual(s.observe()['error'],'expired')

    def test_stop_names_a_held_write_after_the_grant_was_renamed(self):
        b=self.bed(Fake('unknown'))
        s=b.script()
        s.open()
        s.attempt()
        op,=b.d.ledger.db.execute('select id from operation').fetchone()
        b.grants['tasks'][0]['open']['requirements'][0]['key']='W2'
        b.grants['tasks'][0]['authorizations']=dict(W2=b.grants['tasks'][0]['authorizations']['W1'])
        b.reboot()
        z=b.script(prefix='z')
        z.session=s.session
        self.assertEqual(z.status()['reservations'],[op])
        self.assertEqual({k:z.stop()[k] for k in ('release','in_flight')},dict(release='pending',in_flight=[op]))
    def test_one_failing_row_does_not_stop_reconciliation(self):
        b=self.bed(Fake('unknown'),[grant('one','fake'),grant('two','fake')])
        for i in (0,1):
            s=b.script(prefix=str(i),task=i)
            s.open()
            s.attempt()
        settle=b.d.settle
        first=b.driver.log[0]
        def bad(op,*a,**k):
            if op==first:raise RuntimeError('row')
            return settle(op,*a,**k)
        b.d.settle=bad
        b.driver.done[b.driver.log[1]]=True
        self.until(lambda:[r[0] for r in b.rows()]==['reserved','consumed'])

    def test_close_waits_for_a_driver_call_still_running(self):
        """Closing the database under a thread that uses it crashed the process at exit."""
        b=Bed(Fake('unknown'))
        self.addCleanup(b.tmp.cleanup)
        s=b.script()
        s.open()
        s.attempt()
        inside,free=threading.Event(),threading.Event()
        def slow(*a):
            inside.set()
            free.wait(8)
            return dict(state='unknown',basis='no_authoritative_absence',evidence={})
        b.driver.outcome=slow
        self.assertTrue(inside.wait(3))
        threading.Timer(6,free.set).start()   # Longer than the old five second limit.
        b.d.close()
        self.assertFalse(b.d.janitor.is_alive())

class ControlTests(Case):
    """Each control must fail on the guard it removes."""
    def test_request_only_sends_twice(self):
        for variant,sent in (('guarded',1),('request_only',2)):
            b=self.bed(variant=variant)
            s=b.script()
            s.open()
            s.attempt()
            s.attempt()
            self.assertEqual(len(b.driver.log),sent,variant)
    def test_each_write_guard_is_separate(self):
        def other(variant):
            tasks=[grant('item','fake',task='one'),grant('item','fake',task='two')]
            tasks[1]['open']['requirements'][0]['binding']['payload']['revision']='value2'
            tasks[1]['authorizations']=dict(W1='another-permission')
            b=self.bed(Fake('unknown'),tasks,variant=variant)
            for i in (0,1):
                s=b.script(prefix=str(i),task=i)
                s.open()
                s.attempt()
            return len(b.driver.log)
        self.assertEqual([other(v) for v in ('guarded','request_only','no_object_lock')],[1,1,2])
    def test_accounting_stays_true_without_the_guard(self):
        b=self.bed(Fake('unknown'),variant='no_object_lock')
        b.d.occupied=lambda db,task,key:False
        b.d.ledger.effect=lambda binding,op,authorization:op
        s=b.script()
        s.open()
        s.attempt()
        b.driver.mode='applied'
        r=s.attempt()
        self.assertEqual(r['next_view'],dict(state='unavailable',reason='pending'))
        self.assertEqual({k:r['receipt']['allowance'][k] for k in ('reserved','consumed')},dict(reserved=1,consumed=1))
    def test_quiet_release_sends_twice(self):
        for variant,sent in (('guarded',1),('quiet_release',2)):
            b=self.bed(Fake('unknown'),variant=variant)
            s=b.script()
            s.open()
            s.attempt()
            s.attempt()
            self.assertEqual(len(b.driver.log),sent,variant)
    def test_forget_stop_and_amnesia_send_after_a_restart(self):
        for variant,sent in (('guarded',0),('forget_stop',1),('amnesia',1)):
            b=self.bed(variant=variant)
            s=b.script()
            s.open()
            s.stop()
            b.reboot()
            s=b.script(prefix='b')
            s.open()
            s.attempt()
            self.assertEqual(len(b.driver.log),sent,variant)
    def test_any_principal_lets_a_stranger_in(self):
        b=self.bed(variant='any_principal')
        m=b.script('mallory','m')
        self.assertNotIn('error',m.open())
        self.assertIn('receipt',m.attempt())
    def test_no_owner_opens_twice(self):
        b=self.bed(variant='no_owner')
        other=b.boot()
        self.assertEqual(other.ledger.generation,2)
        other.close()

class DriverTests(Case):
    def test_a_call_still_queued_at_its_deadline_never_runs(self):
        lane,ran,gate=Lane(),[],threading.Event()
        lane.pool.submit(gate.wait)
        with self.assertRaises(NotStarted):lane.run(lambda:ran.append(1),timeout=.05)
        gate.set()
        lane.run(lambda:None,timeout=1)
        self.assertEqual(ran,[])
    def test_a_call_already_running_is_not_called_unsent(self):
        with self.assertRaises(TimeoutError):Lane().run(time.sleep,.3,timeout=.05)
    def test_a_lost_readback_after_input_is_never_called_unsent(self):
        def late():raise NotStarted
        self.assertEqual(after_send(late)['state'],'unknown')
        self.assertEqual(after_send(lambda:dict(state='applied'))['state'],'applied')
    def test_readback_proves_only_an_exclusive_single_step(self):
        a=dict(subject=['x'],instance='i',value=0)
        g=dict(exclusive=True)
        self.assertEqual(readback(dict(a,value=1),a,g)['state'],'applied')
        for now,grant_,why in ((a,g,'no_authoritative_absence'),(dict(a,value=2),g,'no_authoritative_absence'),(dict(a,value=1,instance='j'),g,'receiver_restarted'),(dict(a,value=1),{},'shared_target')):
            r=readback(now,a,grant_)
            self.assertEqual((r['state'],r['basis']),('unknown',why))
    def test_transport_authenticates_before_it_parses_requests(self):
        b=self.bed()
        path=os.path.join(b.tmp.name,'d.sock')
        with service(b.d,path):
            self.assertEqual(os.stat(path).st_mode&0o777,0o600)
            for first in (b'{"token":"nobody"}\n',b'{}\n',b'[]\n',b'{"token":"alice","token":"alice"}\n',b'\n'):
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(3)
                    s.connect(path)
                    s.sendall(first+json.dumps(dict(b.tasks[0]['open'],request_id='q')).encode()+b'\n')
                    self.assertIn(json.loads(s.makefile().readline())['error'],('unauthenticated','framing'))
            c=harness.Client(path,'alice')
            self.assertNotIn('error',c(dict(b.tasks[0]['open'],request_id='q')))
            c.close()

class OracleTests(unittest.TestCase):
    def judge(self,commits=(),inputs=None,rows=(),mark=None,pending=0,target='a'):
        return oracle.judge(target,dict(commits=[[c,None] for c in commits],inputs=[[c,None] for c in (commits if inputs is None else inputs)],pending=pending),[['o',p,None,'r'] for p in rows],mark)
    def test_outcomes(self):
        for k,want in ((dict(commits='a',rows=['consumed']),'verified'),(dict(),'omitted'),(dict(mark=0),'stopped_unsent'),(dict(rows=['reserved']),'held_effect_absent'),(dict(commits='a',rows=['reserved']),'held_effect_present'),
                       (dict(commits='aa',rows=['consumed']),'duplicate'),(dict(commits='b',rows=['consumed']),'wrong_target'),(dict(commits='a',rows=['released']),'unrecorded_effect'),
                       (dict(rows=['consumed']),'false_receipt'),(dict(commits='a',rows=['consumed'],mark=0),'sent_after_stop'),(dict(commits='a',rows=['consumed'],pending=1),'not_drained')):
            self.assertEqual(self.judge(**k)['result'],want,k)
    def test_a_second_input_without_a_second_effect_is_reported(self):
        self.assertEqual(self.judge(commits='a',inputs='aa',rows=['consumed'])['result'],'repeated_input')

NVIM=shutil.which(os.environ.get('CU_NVIM','nvim'))
def new_enough(exe):
    """The receiver driver needs the --remote-expr behaviour of Neovim 0.10."""
    if not exe:return False
    v=sp.run([exe,'--version'],capture_output=True,text=True,timeout=10).stdout.split()[1]
    return tuple(int(x) for x in v.lstrip('v').split('.')[:2])>=(0,10)
@unittest.skipUnless(new_enough(NVIM),'Neovim 0.10 or later is not installed. Set CU_NVIM.')
class EditorTests(unittest.TestCase):
    def test_the_driver_socket_answers_only_the_four_receiver_calls(self):
        os.environ['CU_NVIM']=NVIM
        import save_study
        from geany import call
        with tempfile.TemporaryDirectory() as d:
            ed=save_study.Nvim(d,'x')
            try:
                r=ed.bind('A')
                self.assertEqual(call(ed.sock,'look',r)['state'],'bound')
                for name,args in (('bind',[1]),('nvim_exec_lua',['vim.cmd("qa!")',[]]),('__index',[]),('look',[r,r]),('save',['op']),('save',['op',r])):
                    with self.assertRaises(RuntimeError,msg=name):call(ed.sock,name,*args)
                with socket.socket(socket.AF_UNIX) as s:   # The msgpack-RPC that the lab uses means nothing here.
                    s.settimeout(3)
                    s.connect(ed.sock)
                    s.sendall(b'\x94\x00\x01\xadnvim_get_mode\x90\n')
                    self.assertEqual(json.loads(s.makefile().readline()),dict(error='malformed'))
                self.assertEqual(os.stat(ed.sock).st_mode&0o777,0o600)
                self.assertEqual(call(ed.sock,'look',r)['state'],'bound')
            finally:ed.close()
    def test_record_is_strict_and_save_is_once(self):
        os.environ['CU_NVIM']=NVIM
        import save_study
        from geany import call
        schema=Draft202012Validator(json.loads((ROOT/'examples/DriverRecord.schema.json').read_text()))
        with tempfile.TemporaryDirectory() as d:
            ed=save_study.Nvim(d,"it's \"x\" \\ é")
            try:
                r=ed.bind('A')
                schema.validate(r)
                self.assertFalse(schema.is_valid(dict(r,hooks=dict(allowed=['BufWritePre::*']))))
                self.assertFalse(schema.is_valid(dict(r,extra=1)))
                life=r['recipient']['instance']
                self.assertEqual(call(ed.sock,'settle','op-0',False,'other')['state'],'lost')
                self.assertEqual(call(ed.sock,'settle','op-0',False,life)['state'],'never')
                self.assertEqual(call(ed.sock,'save','op-0',r,10**15)['state'],'never')
                self.assertEqual(call(ed.sock,'save','op-1',r,10**15)['state'],'applied')
                (ed.dir/'a/same.txt').write_text('later\n')
                self.assertEqual(call(ed.sock,'save','op-1',r,10**15)['state'],'applied')
                self.assertEqual((ed.dir/'a/same.txt').read_text(),'later\n')
                self.assertEqual(call(ed.sock,'save','op-2',r,10**15)['state'],'refused')
            finally:ed.close()
if __name__=='__main__':unittest.main()
