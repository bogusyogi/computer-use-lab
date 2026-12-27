"""One failing test for each defect the independent review of Edition 14 found."""
import json,os,tempfile,threading,time,unittest
from test_durable import Case,Fake,grant,NVIM,new_enough
from test_operator import OPERATORS,task
from drivers import Lane
from device import NotStarted

class Queued(Fake):
    """A real driver lane that is busy with another call when the send is queued."""
    def __init__(self):
        super().__init__()
        self.lane,self.gate,self.queued=Lane(),threading.Event(),threading.Event()
        self.lane.pool.submit(self.gate.wait,6)
    def deliver(self,op,g,before,timeout,allowed=None):
        self.queued.set()
        return self.lane.run(lambda:Fake.deliver(self,op,g,before,timeout),timeout=5,allowed=allowed)
class SendAfterStop(Case):
    def stop_while_queued(self,variant):
        b=self.bed(Queued(),variant=variant)
        s=b.script()
        s.open()
        act=s.action(s.observe())
        got=[]
        t=threading.Thread(target=lambda:got.append(b.d.call('alice',act)))
        t.start()
        self.assertTrue(b.driver.queued.wait(3))
        z=b.script(prefix='z')
        z.session=s.session
        self.assertEqual(len(z.stop()['in_flight']),1)
        b.driver.gate.set()
        t.join(5)
        return b,got[0]
    def test_a_send_still_queued_at_the_stop_never_leaves(self):
        b,r=self.stop_while_queued('guarded')
        self.assertEqual((b.driver.log,r['error']),([],'not_sent'))
    def test_control_queued_send(self):
        b,r=self.stop_while_queued('queued_send')
        self.assertEqual(len(b.driver.log),1)

class DecidedOperations(Case):
    def held(self,tasks,driver=None):
        b=self.bed(driver or Fake('unknown'),tasks,operators=OPERATORS)
        s=b.script()
        s.open()
        s.attempt()
        self.until(lambda:b.d.operator('olga',dict(verb='held'))['held'][0]['basis']!='not_checked')
        h=b.d.operator('olga',dict(verb='held'))['held'][0]
        self.assertTrue(b.d.operator('olga',dict(verb='settle',operation=h['operation'],saw=h['saw'],decision='not_applied',evidence=dict(kind='inspection',statement='The counter still reads zero.')))['recorded'])
        return b,s,h['operation']
    def test_stop_says_an_input_may_still_land(self):
        b,s,op=self.held([task('t0','A')])
        r=s.stop()
        self.assertEqual((r['release'],r['in_flight']),('pending',[op]))
    def test_a_restart_that_rules_out_late_input_is_remembered(self):
        b,s,op=self.held([task('t0','A'),task('t1','B')])
        b.driver.instance='i2'
        self.until(lambda:b.d.ledger.db.execute("select count(*) from follow where found='fenced'").fetchone()[0]==1)
        self.assertEqual(b.d.operator('olga',dict(verb='held'))['contradicted'],[])
        b.grants['tasks']=b.grants['tasks'][1:]   # The host retires the finished task.
        b.reboot()
        b.driver.mode='applied'
        z=b.script(prefix='z')
        z.g=b.tasks[1]
        z.open()
        self.assertEqual(z.attempt().get('error','sent'),'sent')
    def test_what_blocks_an_object_is_listed(self):
        import attention
        b,s,op=self.held([task('t0','A'),task('t1','B')])
        self.assertEqual([x['operation'] for x in b.d.operator('olga',dict(verb='held'))['blocking']],[op])
        self.assertEqual([(x['operation'],x['driver']) for x in attention.blocking(b.store)],[(op,'fake')])

@unittest.skipUnless(new_enough(NVIM),'Neovim 0.10 or later is not installed')
class NeovimFifo(unittest.TestCase):
    def test_a_destination_that_became_a_fifo_is_refused(self):
        os.environ['CU_NVIM']=NVIM
        import save_study
        from geany import call
        with tempfile.TemporaryDirectory() as d:
            e=save_study.Nvim(d,'x')
            try:
                r=e.bind('A')
                p=e.dir/'a/same.txt'
                p.unlink()
                os.mkfifo(p)
                self.assertEqual(call(e.sock,'look',r,timeout=3)['state'],'held')
                self.assertEqual(call(e.sock,'save','f',r,10**15,timeout=3)['state'],'refused')
                self.assertEqual(call(e.sock,'verify',r,timeout=3),dict(match=False))
            finally:e.close()

class Judges(unittest.TestCase):
    def test_storage_judge_sees_a_receipt_without_a_write(self):
        import storage_study
        result,faults=storage_study.judge('full_at_reserve',dict(retry='confirmed'),[],dict(volume_full=1),['consumed'])
        self.assertIn('false_receipt',faults)
if __name__=='__main__':unittest.main()
