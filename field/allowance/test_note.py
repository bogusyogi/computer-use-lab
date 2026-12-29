"""Late note approval checks with real SQLite and the manual report fixture."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import sqlite3
import sys
from threading import Barrier
import unittest
from replay import HERE, Pause, CASES, offline, run, service
from cancel import Manual


class Trial(Pause):
    def execute(self):
        test=self.when
        self.when="expire_between"
        self.prepare()
        self.worker()
        self.when="continued"
        assert self.archives==["r18"] and not self.notes
        self.offer=self.svc.note_offer(self.job)
        assert self.offer and self.offer["payload"]=="B" and self.offer["destination"]=="notes"
        test(self)
        assert self.archives==["r18"] and self.notes in ([],["B"]) and self.adds==len(self.notes)


class Changes(Pause):
    def hook(self,stage):
        if stage=="before_save":
            with closing(service.record(self.svc.db)) as c:
                j=c.execute("select * from jobs").fetchone()
                if self.when=="goal":
                    d=json.loads(j["goal"])|dict(document="other")
                    c.execute("update jobs set goal=?",(json.dumps(d),))
                if self.when=="pick":c.execute("update jobs set pick=0")
                if self.when=="base":c.execute("update jobs set base='different'")
                if self.when=="choices":
                    items=json.loads(j["choices"])
                    items[j["pick"]]["ref"]="replacement"
                    c.execute("update jobs set choices=?",(json.dumps(items),))


class Note(unittest.TestCase):
    def test_matrix(self):
        a,b=[json.loads((HERE/(name+".json")).read_text()) for name in ("before","after")]
        self.assertEqual(set(a),set(CASES))
        self.assertEqual(set(b),set(CASES))
        for k in ("expire_between","missing","binding","expired_restart"):
            self.assertEqual(a[k]["adds"],1)
            self.assertEqual(b[k],dict(archives=1,adds=0,notes=0,immediate=None,
                                      final="stopped",steps=dict(archive="proven")))
        for k in ("withdraw_waiting","withdraw_idle"):
            self.assertEqual((a[k]["immediate"],b[k]["immediate"]),("ready","stopped"))
            self.assertEqual((b[k]["archives"],b[k]["adds"]),(0,0))
        for k in ("ordinary","restart","after_note"):
            self.assertEqual(a[k],b[k])
            self.assertEqual((b[k]["archives"],b[k]["adds"],b[k]["final"]),(1,1,"done"))
        self.assertEqual(a["expire_early"],b["expire_early"])

    def test_changed_after_archive(self):
        for name in ("goal","pick","base","choices"):
            with self.subTest(change=name):
                r=run(Changes,name)
                self.assertEqual((r["final"],r["archives"],r["adds"]),("stopped",1,0))

    def test_new_decision(self):
        def check(f):
            self.assertFalse(f.call("allow",job=f.job,generation=2,item="r18")["ok"])
            self.assertFalse(f.call("approve_note",job=f.job,proposal=f.offer,seconds=60)["ok"])
            for changed in ("requirement","job","generation","object","destination","payload","challenge"):
                offer=f.offer|{changed:3 if changed=="generation" else "other"}
                self.assertFalse(f.svc.approve_note(offer,changed)["ok"])
            self.assertFalse(f.svc.approve_note(f.offer|dict(extra="other"),"more")["ok"])
            self.assertFalse(f.svc.approve_note(f.offer|dict(generation=True),"kind")["ok"])
            a=f.svc.approve_note(f.offer,"decision")
            self.assertTrue(a["ok"])
            self.assertFalse(f.svc.approve_note(f.offer,"second")["ok"])
            self.assertIsNone(f.svc.note_offer(f.job))
            f.svc=Manual(f.svc.db)
            self.assertEqual(f.svc.approve_note(f.offer,"decision"),a)
            f.worker()
            self.assertEqual(f.notes,["B"])
            self.assertEqual(f.svc.approve_note(f.offer,"decision"),a)
            self.assertFalse(f.svc.approve_note(f.offer|dict(payload="other"),"decision")["ok"])
            f.worker()
            self.assertEqual(f.adds,1)
        run(Trial,check)

    def test_expire_again(self):
        def check(f):
            self.assertTrue(f.svc.approve_note(f.offer,"first")["ok"])
            with closing(service.record(f.svc.db)) as c:c.execute("update note_review set until=0")
            f.worker()
            self.assertFalse(f.notes)
            new=f.svc.note_offer(f.job)
            self.assertNotEqual(new["challenge"],f.offer["challenge"])
            self.assertFalse(f.svc.approve_note(f.offer,"again")["ok"])
            self.assertTrue(f.svc.approve_note(new,"new")["ok"])
            f.worker()
            self.assertEqual(f.adds,1)
        run(Trial,check)

    def test_competing(self):
        def check(f):
            gate=Barrier(8)
            def submit(i):
                gate.wait(timeout=8)
                return f.svc.approve_note(f.offer,"approve-"+str(i))["ok"]
            with ThreadPoolExecutor(max_workers=8) as pool:
                self.assertEqual(sum(pool.map(submit,range(8))),1)
            f.worker()
            self.assertEqual(f.notes,["B"])
        run(Trial,check)

    def test_cancel_withdraw(self):
        for case in ("cancel_before","cancel_after","withdraw"):
            def check(f):
                if case!="cancel_before":self.assertTrue(f.svc.approve_note(f.offer,"allow")["ok"])
                self.assertTrue(f.call("take_back" if case=="withdraw" else "cancel",job=f.job)["ok"])
                self.assertIsNone(f.svc.note_offer(f.job))
                self.assertFalse(f.svc.approve_note(f.offer,"different")["ok"])
                f.worker()
                self.assertFalse(f.notes)
            with self.subTest(case=case):run(Trial,check)

    def test_rollback(self):
        def check(f):
            with closing(service.record(f.svc.db)) as c:
                c.execute("""create trigger lost before insert on calls
                             when new.request='one' begin select raise(abort,'receipt failure'); end""")
                with self.assertRaises(sqlite3.IntegrityError):f.svc.approve_note(f.offer,"one")
                self.assertEqual(f.offer,f.svc.note_offer(f.job))
                c.execute("drop trigger lost")
            self.assertTrue(f.svc.approve_note(f.offer,"one")["ok"])
            f.worker()
            self.assertEqual(f.adds,1)
        run(Trial,check)

    def test_duration(self):
        def check(f):
            for i,n in enumerate((False,0,-1,None,"10",{})):
                self.assertFalse(f.svc.approve_note(f.offer,"bad"+str(i),n)["ok"])
            self.assertEqual(f.svc.note_offer(f.job),f.offer)
            self.assertFalse(f.notes)
        run(Trial,check)

    def test_changed_receipt(self):
        for sql in ("delete from archive_proof","update yes set content='different'",
                    "update jobs set base='different'","update jobs set pick=0"):
            def check(f):
                with closing(service.record(f.svc.db)) as c:c.execute(sql)
                self.assertIsNone(f.svc.note_offer(f.job))
                self.assertFalse(f.svc.approve_note(f.offer,"test")["ok"])
                self.assertFalse(f.notes)
            with self.subTest(change=sql):run(Trial,check)


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
