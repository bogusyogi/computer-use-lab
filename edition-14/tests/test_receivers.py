"""Both editor receivers against hostile and late input. Real editors, no device. Skipped where they cannot run.

The Geany tests need an unprivileged user (private Xorg). The record says which ran.
"""
import json,os,shutil,socket,sys,tempfile,time,unittest
from pathlib import Path
LAB=Path(__file__).resolve().parents[1]/'lab/durable'
sys.path.insert(0,str(LAB))
from test_durable import NVIM,new_enough
from geany import call

SHAPES=(b'{"call":1,"args":[]}',b'{"call":"look","args":[1]}',b'{"call":"look","args":[{}]}',b'{"call":"save","args":["o",{},1]}',b'{"call":"save","args":[1,2,3]}',
    b'{"call":"settle","args":[null,null]}',b'{"call":"settle","args":["o",false,"i"]}',b'{"call":"verify","args":[{"destination":1}]}',b'{"call":"look","args":[{"recipient":{},"revision":{},"destination":{},"serialization":{}}]}',
    b'{"call":null,"args":null}',b'{"args":[]}',b'{}',b'[]',b'1',b'"x"',b'',b'{',b'\x00\x01\x02',b'\xff\xfe',b'{"call":"look","args":{}}',b'[' * 3000,b'{"call":"'+b'a'*70000+b'","args":[]}')
def send(path,raw,timeout=4):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(timeout)
        s.connect(path)
        try:
            s.sendall(raw+b'\n')
            return s.makefile('rb').readline()
        except (BrokenPipeError,ConnectionResetError):return b''
def fuzz(record):
    """Every shape, then each member of a real record replaced by each wrong type."""
    yield from SHAPES
    for part in ('recipient','revision','destination','serialization'):
        for k in record[part]:
            for bad in (None,1,'x',[],{}):
                if type(bad)==type(record[part][k]):continue
                r=json.loads(json.dumps(record))
                r[part][k]=bad
                for name in ('look','verify'):yield json.dumps(dict(call=name,args=[r])).encode()

class Receiver:
    """What both receivers must do. A subclass supplies an editor with drafts, a way to read them and a way to be busy."""
    def test_wrong_shapes_leave_the_editor_and_drafts_alone(self):
        r=self.ed.bind_record()
        before=self.drafts()
        sent=0
        for sock in self.sockets:
            for raw in fuzz(r):
                send(sock,raw)
                sent+=1
                self.assertIsNone(self.ed.p.poll(),(sent,raw[:80]))
        self.assertGreater(sent,60)
        self.assertEqual(self.drafts(),before)
        self.assertEqual(call(self.ed.sock,'look',r)['state'],'bound')
    def test_a_silent_client_does_not_freeze_the_editor(self):
        r=self.ed.bind_record()
        idle=[socket.socket(socket.AF_UNIX) for _ in range(3)]
        for c in idle:c.connect(self.ed.sock)
        idle[0].sendall(b'{"call":')
        t=time.monotonic()
        self.assertEqual(call(self.ed.sock,'look',r)['state'],'bound')
        self.drafts()
        self.assertLess(time.monotonic()-t,1.0)
        for c in idle:c.close()
    def test_an_expired_save_never_runs(self):
        r=self.ed.bind_record()
        before=self.ed.files()
        past=int((time.monotonic()-1)*1e6)
        self.assertEqual(call(self.ed.sock,'save','late',r,past)['state'],'never')
        self.assertEqual(call(self.ed.sock,'save','late',r,10**15)['state'],'never')   # Once never, always never.
        self.assertEqual(self.ed.files(),before)

class GeanyOnly:
    def test_a_destination_that_became_a_fifo_is_refused_without_freezing(self):
        r=self.ed.bind_record()
        p=self.ed.dir/'a/same.txt'
        p.unlink()
        os.mkfifo(p)
        self.assertEqual(call(self.ed.sock,'look',r,timeout=3)['state'],'held')
        self.assertEqual(call(self.ed.sock,'verify',r,timeout=3),dict(match=False))
        self.drafts()
    def test_the_lab_socket_survives_values_that_name_nothing(self):
        for raw in (b'{"call":"nul","args":[999]}',b'{"call":"rename","args":[999,"x"]}',b'{"call":"bind","args":[999]}',b'{"call":"open","args":["/nonexistent/x"]}'):
            send(self.ed.lab,raw)
            self.assertIsNone(self.ed.p.poll(),raw)
        self.drafts()

@unittest.skipUnless(new_enough(NVIM),'Neovim 0.10 or later is not installed')
class NeovimReceiver(Receiver,unittest.TestCase):
    def setUp(self):
        os.environ['CU_NVIM']=NVIM
        import save_study
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.ed=save_study.Nvim(d.name,'alpha')
        self.addCleanup(self.ed.close)
        self.ed.bind_record=lambda:self.ed.bind('A')
        self.sockets=[self.ed.sock]
    def drafts(self):return self.ed.drafts()
    def test_a_draft_with_a_nul_byte_is_not_written(self):
        r=self.ed.bind('A')
        before=self.ed.files()
        self.ed.lua("vim.api.nvim_buf_call(A,function()vim.cmd([==[call setline(1,\"ab\\ncd\")]==])end)")
        v=call(self.ed.sock,'save','nul',r,10**15)
        self.assertEqual((v['state'],v.get('why')),('refused','format'),v)
        self.assertEqual(self.ed.files(),before)

GEANY=shutil.which('geany') and os.geteuid()!=0
@unittest.skipUnless(GEANY,'needs Geany and an unprivileged user')
class GeanyReceiver(GeanyOnly,Receiver,unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import geany_study,desktop
        cls.S=geany_study
        cls.top=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.x=desktop.display()
        cls.env=cls.x.__enter__()
        cls.plugin=geany_study.build(cls.top.name)
    @classmethod
    def tearDownClass(cls):
        cls.x.__exit__(None,None,None)
        cls.top.cleanup()
    def setUp(self):
        d=tempfile.TemporaryDirectory(dir=self.top.name,ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        self.ed=self.S.Editor(d.name,self.env,self.plugin,'alpha\n')
        self.addCleanup(self.ed.close)
        self.ed.bind_record=lambda:self.ed.ask('bind',self.ed.A)
        self.sockets=[self.ed.sock,self.ed.lab]
    def drafts(self):return self.ed.docs()
    def test_a_draft_with_a_nul_byte_is_not_written(self):
        self.ed.ask('nul',self.ed.A)
        before=self.ed.files()
        r=self.ed.ask('bind',self.ed.A)
        v=call(self.ed.sock,'save','nul',r,10**15)
        self.assertEqual((v['state'],v.get('why')),('refused','format'),v)
        self.assertEqual(self.ed.files(),before)
if __name__=='__main__':unittest.main()
