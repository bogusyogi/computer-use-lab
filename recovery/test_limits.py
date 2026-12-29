"""Independent processes share the same host decisions."""
from concurrent.futures import ProcessPoolExecutor
import json,sys,time,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'control'))
from wire import Approval
from budget import RequestBudget

scope=dict(actor='user',account='work',chat='A',verb='send')
message=dict(id='item',to='person@example.test',body='é')
url='http://127.0.0.1/send'
body=json.dumps(message,ensure_ascii=False,separators=(',',':')).encode()

def run(path):
    return Approval(path,'one').claim(scope,url,body),RequestBudget(path,'one').reserve()

class Limits(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'host'
        self.grant=Approval(self.path,'one')
        self.grant.issue(scope,url,message,time.time()+60)
        self.budget=RequestBudget(self.path,'one')
        self.budget.create(3)

    def test_content_and_scope(self):
        for key in scope:
            self.assertFalse(self.grant.claim(dict(scope,**{key:'other'}),url,body))
        self.assertFalse(self.grant.claim(scope,url+'?changed',body))
        self.assertFalse(self.grant.claim(scope,url,body+b' '))
        with self.assertRaises(ValueError):
            self.grant.issue(scope,url,dict(message,body='another'),time.time()+100)
        self.assertTrue(self.grant.claim(scope,url,body))

    def test_transfer(self):
        old=self.grant.transfer()
        new=Approval(self.path,'one').transfer()
        self.assertGreater(new,old)
        self.assertFalse(self.grant.claim(scope,url,body))
        self.assertFalse(self.grant.claim_current(scope,url,body,old))
        self.assertTrue(self.grant.claim_current(scope,url,body,new))
        self.assertIsNone(self.grant.transfer())
        self.assertFalse(self.grant.claim_current(scope,url,body,new))

    def test_many_callers(self):
        with ProcessPoolExecutor(6) as pool:
            claims,budget=zip(*pool.map(run,[self.path]*36))
        self.assertEqual(sum(claims),1)
        self.assertEqual(sum(budget),3)
        self.budget.create(500)
        self.assertFalse(self.budget.reserve())
        self.assertFalse(self.grant.revoke())
        self.assertEqual(self.grant.status(),'unknown')

    def test_reissue_does_not_extend(self):
        expired=Approval(self.path,'expired')
        expired.issue(scope,url,message,0)
        expired.issue(scope,url,message,time.time()+300)
        self.assertFalse(expired.claim(scope,url,body))

if __name__=='__main__':unittest.main(verbosity=2)
