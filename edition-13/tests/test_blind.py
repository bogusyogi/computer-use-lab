from pathlib import Path
import unittest,json,hashlib
from collections import Counter
root=Path(__file__).resolve().parents[1]/'lab/blind'
def data(key):return json.loads((root/(key+'.json')).read_text())
class TransferTests(unittest.TestCase):
    def test_frozen(self):
        for line in (root/'frozen.sha256').read_text().splitlines():
            h,n=line.split()
            self.assertEqual(hashlib.sha256((root/n).read_bytes()).hexdigest(),h)
        self.assertEqual((root/'trial.py').read_text().replace("('mousepad','l3afpad','geany','legacy')","('geany',)"),
                         (root/'geany_check.py').read_text())
    def test_artifacts(self):
        r=data('runs')['rows']
        self.assertEqual(len(r),36)
        self.assertEqual(sum(x['status']=='no_target' for x in r),9)
        rows=[x for x in r if x['app']!='geany']+data('geany')['rows']
        self.assertEqual(len(set((x['app'],x['case'],x['route']) for x in rows)),36)
        for x in rows:
            if x['route']=='gio' and x['app'] in ('l3afpad','geany'):
                self.assertFalse(x['sent'])
                self.assertEqual(x['status'],'no_export')
            else:self.assertTrue(x['sent'] and x['target'] and x['other'])
    def test_interruption(self):
        r=data('race')['rows']
        self.assertEqual(len({(x['app'],x['case'],x['route']) for x in r}),18)
        for x in r:
            self.assertEqual(x['first'].strip(),'xyz'[x['case']] if x['route']=='menu' else 'seed')
            self.assertEqual(x['second'].strip(),'q' if x['route']=='shortcut' else 'keep')
            self.assertEqual(x['sent'],x['route']!='guarded')
            self.assertTrue(x['kept_active'])
    def test_sdk(self):
        r=data('sdk')
        self.assertEqual(len(set(r['names'])),7)
        self.assertEqual([x['error'] for x in r['calls']],[False]*10+[True])
        for i in (0,3,6):
            a,b,c=[x['output'] for x in r['calls'][i:i+3]]
            self.assertEqual(a['value'],c['value'])
            self.assertNotEqual(a['value'],b['value'])
        self.assertTrue(r['calls'][-2]['output']['disk_matches'])
        self.assertEqual(r['calls'][-1]['output']['reason'],'spent')

