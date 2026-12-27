"""Re-derive Edition 14's claims from its recordings, and require them to come from the code in this package."""
import hashlib,json,sys,unittest
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'lab/durable'
REC=LAB/'recorded14/final'
OLD=LAB/'frozen14'   # The exact Edition 14 files these recordings name. The working code has changed since.
sys.path.insert(0,str(LAB));sys.path.insert(0,str(ROOT/'tools'))
import audit,shards
def data(n):return json.loads((REC/(n+'.json')).read_text())
FILES=[p.stem for p in REC.glob('*.json') if p.stem!='INDEX']
class Pins(unittest.TestCase):
    def test_every_recording_was_made_by_the_kept_code(self):
        self.assertEqual(len(FILES),15)
        for n in FILES:
            sources=data(n)['sources']
            self.assertGreaterEqual(len(sources),18,n)
            for name,digest in sources.items():
                self.assertEqual(shards.sha(OLD/'lab'/(name if '/' in name else 'durable/'+name)),digest,(n,name))
class Claims(unittest.TestCase):
    def test_guarded_rows_and_controls(self):
        for n in ('scenarios-g','live14-browser-g','live14-gtk-g'):
            for r in data(n)['rows']:self.assertEqual(r['result'],'held' if r['variant']=='guarded' else 'failed',(n,r))
        for n in ('matrix-browser-g','matrix-gtk-g'):
            for r in data(n)['rows']:
                if r['variant']=='guarded':self.assertEqual(r['faults'],[],(n,r['id']))
        for n in ('neovim-g','geany-g'):
            for r in data(n)['rows']:
                if r['arm']=='guarded':self.assertEqual((r['faults'],r['result'] in ('saved','held','held_reserved')),([],True),(n,r['id'],r['case']))
        for r in data('late-checks-g')['rows']:self.assertEqual((r['inputs']+r['other_button'])==0,r['variant']=='guarded',r)
    def test_storage_keeps_its_limits_visible(self):
        g=[r for r in data('storage-g')['rows'] if r['variant']=='guarded']
        self.assertEqual({r['case'] for r in g if r['result']=='duplicate'},{'lying_disk_delivered'})
        bad=[r for r in g if r['result']=='error']
        self.assertEqual([(r['case'],r['inputs'],r['observed']['boot']) for r in bad],[('full_at_boot',[],'refused_to_start')])
        for r in data('storage-g')['rows']:
            if r['variant']!='guarded':self.assertTrue(r['faults'] and r['result']!='not_injected',r['id'])
    def test_stop_waiting_runs(self):
        rows=data('clickwait-g')['rows']
        self.assertGreaterEqual(len(rows),1500)
        self.assertEqual(Counter((r['result'],r['inputs']) for r in rows),{('held',0):len(rows)})
    def test_campaign(self):
        for name,digest in json.loads((REC/'campaign/manifest.json').read_text())['files'].items():self.assertEqual(shards.sha(OLD/name),digest,name)
        r=audit.check(REC/'campaign',current=False)
        self.assertEqual((r['eligible_for_review'],r['cohort'],r['outcomes']),(True,'linux-gtk-chromium-durable-14',dict(browser=dict(verified=500),native=dict(verified=500))))
    def test_chapter_quotes_the_rows(self):
        from numbers14 import blocks
        text=(ROOT/'21-permission.md').read_text()
        for b in blocks():self.assertIn(b,text)
if __name__=='__main__':unittest.main()
