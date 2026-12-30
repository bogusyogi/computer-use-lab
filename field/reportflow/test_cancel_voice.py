"""Exercise late proof, silence and isolation using the lab service record."""
from test_stop import ReportStop,service,unittest

class LateProof(unittest.TestCase):
    setUp=ReportStop.setUp
    def message(self,job='A'):
        with service.Tx(self.c):return [s['text'] for s in self.q.report(self.c,job)['speech'] if s['state']=='playing']
    def arrange(self,step,voice=False):
        self.worker=service.Worker(self.db,'A')
        self.addCleanup(self.worker.c.close)
        self.worker.epoch=0
        if step=='save':self.worker.step('archive','proven')
        self.worker.step(step,'sent')
        response=self.ch.stop(self.turn) if voice else self.q.call(dict(call='cancel',job='A',request='cancel'))
        self.assertTrue(response['ok'])
    def test_archive_confirmed(self):
        self.arrange('archive')
        self.worker.step('archive','proven')
        self.assertEqual(self.message(),['Cancelled. Archive was already completed.'])
        self.assertEqual(self.message('B'),['Working.'])
    def test_note_confirmed(self):
        self.arrange('save')
        self.worker.step('save','proven')
        self.assertEqual(self.message(),['Cancelled. The archive and note were already completed.'])
    def test_voice_stop(self):
        self.arrange('archive',voice=True)
        self.worker.step('archive','proven')
        self.assertEqual(self.message(),[])
    def test_hush(self):
        self.arrange('archive')
        self.q.do_hush(self.c,{'job':'A'})
        self.worker.step('archive','proven')
        self.assertEqual(self.message(),[])
    def test_unknown(self):
        self.arrange('archive')
        self.worker.step('archive','unknown')
        self.assertEqual(self.message(),['Cancelled. Check whether Archive was completed.'])

if __name__=='__main__':unittest.main(defaultTest='LateProof')
