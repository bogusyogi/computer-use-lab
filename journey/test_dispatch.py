"""Run with CU_CHROMIUM set to the Chromium executable, from the repository root."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dispatch import SinglePost, claim, digest
from journey import Reports
from service import Tx, alive, record

ITEM = {'id': 'r17', 'ref': 'original'}


def seed(path, url):
    db = record(path)
    goal = json.dumps(dict(site=url, document='notes'))
    db.execute("insert into jobs(id,goal,state) values('a',?,'ready')", (goal,))
    job = dict(db.execute("select * from jobs").fetchone())
    db.execute("insert into yes values('a',1,?,?,'given')",
               (digest(job, ITEM, 'notes'), time.time() + 300))
    db.close()
    return job


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    @unittest.skipUnless(sys.platform == 'linux', 'Linux process state')
    def test_dead_worker_before_reaping(self):
        p = subprocess.Popen([sys.executable, '-c', 'pass'])
        self.addCleanup(p.wait)
        os.waitid(os.P_PID, p.pid, os.WEXITED | os.WNOWAIT)
        self.assertFalse(alive(p.pid))
        self.assertTrue(alive(os.getpid()))

    def test_claim(self):
        path = self.root/'host'
        job = seed(path, 'http://example.invalid/')
        db = record(path)
        self.addCleanup(db.close)
        with self.assertRaises(RuntimeError):
            claim(db, job, ITEM, 'notes')
        with Tx(db):
            for key, value in [('epoch', 2), ('generation', 3)]:
                self.assertTrue(claim(db, dict(job, **{key:value}), ITEM, 'notes'))
            self.assertTrue(claim(db, job, ITEM, 'different'))
            self.assertTrue(claim(db, job, dict(ITEM,ref='changed'), 'notes'))
            changed = json.dumps(dict(site='another',document='notes'))
            db.execute('update jobs set goal=?',(changed,))
            self.assertTrue(claim(db,dict(job,goal=changed),ITEM,'notes'))
            db.execute('update jobs set goal=?',(job['goal'],))
            db.execute("update yes set state='taken back'")
            self.assertTrue(claim(db,job,ITEM,'notes'))
            db.execute("update yes set state='given',until=0")
            self.assertTrue(claim(db,job,ITEM,'notes'))
            db.execute('update yes set until=?',(time.time()+30,))
        with self.assertRaisesRegex(ValueError,'rollback'):
            with Tx(db):
                self.assertIsNone(claim(db,job,ITEM,'notes'))
                raise ValueError('rollback')
        barrier = threading.Barrier(12, timeout=10)
        def compete(_):
            c = record(path)
            try:
                barrier.wait()
                with Tx(c):
                    return claim(c, job, ITEM, 'notes')
            finally:
                c.close()
        with ThreadPoolExecutor(12) as pool:
            self.assertEqual(list(pool.map(compete,range(12))).count(None), 1)
        self.assertEqual(db.execute('select state from yes').fetchone()[0],'used')
        self.assertEqual(db.execute('select count(*) from steps').fetchone()[0],1)

    def restore(self, outside):
        site = Reports('lost_reply')
        self.addCleanup(site.http.server_close)
        self.addCleanup(site.http.shutdown)
        target = self.root/'target'
        target.mkdir()
        ledger = (self.root if outside else target)/'ledger'
        job = seed(ledger,site.url)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            def launch():
                return pw.chromium.launch_persistent_context(
                    target/'profile', executable_path=os.environ['CU_CHROMIUM'],
                    headless=True, service_workers='block')
            with launch() as browser:
                page = browser.new_page()
                page.goto(site.url)
                page.evaluate("localStorage.phase='before'")
            image = self.root/'image'
            shutil.copytree(target,image,symlinks=True)
            for i in range(2):
                if i:
                    shutil.rmtree(target)
                    shutil.copytree(image,target,symlinks=True)
                with launch() as browser:
                    page = browser.new_page()
                    page.goto(site.url)
                    self.assertEqual(page.evaluate('localStorage.phase'),'before')
                    page.evaluate("localStorage.phase='after'")
                    db = record(ledger)
                    with Tx(db):
                        reason = claim(db,job,ITEM,'notes')
                    db.close()
                    if i and outside:
                        self.assertEqual(reason,'it has already gone out')
                        continue
                    self.assertIsNone(reason)
                    gate = SinglePost(site.url+'archive/r17')
                    page.route('**/*',gate)
                    page.evaluate("""async () => {
                      const post=(id,body)=>fetch('/archive/'+id+'?press=1-123',
                          {method:'POST',body}).catch(()=>null)
                      await post('wrong')
                      await post('r17','unexpected')
                      await Promise.all([post('r17'),post('r17')])
                    }""")
                    self.assertTrue(gate.error)
                    self.assertEqual(site.log,['r17']*(i+1))
        self.assertEqual(site.log,['r17']*(1 if outside else 2))

    def test_external_ledger_one(self):
        self.restore(True)

    def test_restored_ledger_two(self):
        self.restore(False)


if __name__ == '__main__':
    unittest.main(verbosity=2)
