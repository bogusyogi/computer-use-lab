"""Re-derive Edition 15's claims from its recordings, and require them to come from the code in this package."""
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'lab/durable'
REC=LAB/'recorded15'
sys.path.insert(0,str(LAB));sys.path.insert(0,str(ROOT/'tools'))
import audit,shards
def data(p):return json.loads(p.read_text())
STUDIES=sorted(p for p in REC.glob('*.json'))
STOCK=sorted(REC.glob('stock/*.json'))
class Pins(unittest.TestCase):
    def test_every_recording_was_made_by_this_code(self):
        self.assertEqual(len(STUDIES),12)
        for p in STUDIES:
            s=data(p)['sources']
            self.assertGreaterEqual(len(s),18,p.name)
            for n,h in s.items():self.assertEqual(shards.sha(LAB/n) if '/' not in n else shards.sha(ROOT/'lab'/n),h,(p.name,n))
        self.assertTrue(STOCK)
        for p in STOCK:
            for n,h in data(p)['sources'].items():self.assertEqual(shards.sha(ROOT/'lab/stock'/n),h,(p.name,n))
class Claims(unittest.TestCase):
    def test_guarded_linux_trials(self):
        for p in STUDIES:
            bad=[r for r in data(p)['rows'] if r.get('variant',r.get('arm','guarded'))=='guarded' and (r.get('faults') or r['result'] in ('error','failed'))]
            if p.stem=='storage':self.assertEqual({r['case'] for r in bad},{'lying_disk_delivered'})
            else:self.assertEqual(bad,[],p.name)
    def test_controls_of_the_review_fail(self):
        for r in data(REC/'review15.json')['rows']:
            if r['variant']=='edition14':self.assertTrue(r['faults'],r['id'])
    def test_campaign(self):
        r=audit.check(REC/'campaign')
        self.assertEqual((r['eligible_for_review'],r['cohort']),(True,'linux-gtk-chromium-durable-15'))
    def test_stock_limits_stay_visible(self):
        """Only these faults are known limits of an application with nothing of ours inside. Any other one fails here."""
        known=dict(gap_edited={'wrong_bytes'},gap_outside_write={'wrong_bytes','overwrote_outside_write'},edited_and_restored={'unseen_edit'},gap_press_window={'wrong_document'},gap_press_tab={'wrong_document'},frozen={'late_write'})
        for p in STOCK:
            for r in data(p)['rows']:
                if r['variant'].startswith('guarded'):
                    self.assertNotIn(r['result'],('error','not_injected'),(p.name,r['id'],r['case']))
                    self.assertLessEqual(set(r['faults']),known.get(r['case'],set()),(p.name,r['id'],r['case']))
                    self.assertNotIn('false_receipt',r['faults'])
    def test_rows(self):
        for p in REC.glob('rows/*.json'):
            for r in data(p)['rows']:
                if r['variant']=='guarded':self.assertEqual(r['result'],'held' if r['case']=='absent' else 'pressed',(p.name,r['id']))
    def test_chapter_quotes_the_rows(self):
        from numbers15 import blocks
        text=(ROOT/'22-review.md').read_text()
        for b in blocks():self.assertIn(b,text)
if __name__=='__main__':unittest.main()
