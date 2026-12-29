"""Service and receipt semantics. No network or device."""
from contextlib import closing
import json
import sqlite3
import sys
import unittest
from replay import Pause, run, HERE, offline, service


class Check(Pause):
    def execute(self):
        self.prepare()
        self.when(self)
        assert not self.archives and not self.notes


class Views(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((HERE/"views.json").read_text())

    def test_snapshot(self):
        for d in self.data.values():
            self.assertEqual(d["duplicate"],d["authorized"])
            self.assertIsNone(d["end"]["receipt"])
            self.assertFalse(d["old_choice"]["ok"])
            self.assertEqual(d["old_choice"]["next_view"],d["selected"]["next_view"])
            self.assertEqual(d["authorized"]["goal"]["effects"]["archive"]["available"],1)
            self.assertEqual(d["authorized"]["goal"]["effects"]["note"]["permission"],"waiting")
            self.assertEqual(d["end"]["goal"]["effects"]["archive"]["available"],0)
            for op in ("archive","note"):
                self.assertNotEqual(d["first"]["goal"]["effects"][op]["key"],
                                    d["selected"]["goal"]["effects"][op]["key"])
                self.assertEqual(d["end"]["goal"]["effects"][op]["key"],
                                 d["authorized"]["goal"]["effects"][op]["key"])

    def test_no_raw_fields(self):
        raw=json.dumps(self.data)
        for t in ("private-doc","private-report","private-url","private-request","r17","r18","Finance","Sales",
                  '"why"','"speech"','"challenge"','"ref"'):
            self.assertNotIn(t,raw)

    def test_progress(self):
        ordinary=self.data["ordinary"]
        self.assertEqual(ordinary["archive_pending"]["goal"]["effects"]["archive"]["reserved"],1)
        self.assertEqual(ordinary["archive_verified"]["goal"]["satisfied"],["archive"])
        self.assertEqual(ordinary["note_pending"]["goal"]["uncertain"],["note"])
        self.assertEqual(ordinary["end"]["goal"]["open"],[])
        self.assertEqual(ordinary["lost_proof"]["next_view"]["next"],"reconcile")
        self.assertEqual(ordinary["lost_proof"]["goal"]["satisfied"],[])
        renewed=self.data["expired"]
        self.assertEqual(renewed["review"]["next_view"]["next"],"review_note")
        self.assertEqual(renewed["note_only"]["goal"]["effects"]["archive"]["consumed"],1)
        self.assertEqual(renewed["note_only"]["goal"]["effects"]["note"]["available"],1)

    def test_cancellation_in_flight(self):
        d=self.data["cancel_late"]
        self.assertEqual(d["cancel"]["goal"]["satisfied"],["archive"])
        self.assertEqual(d["cancel"]["goal"]["uncertain"],["note"])
        self.assertEqual(d["end"]["goal"]["satisfied"],["archive","note"])
        self.assertEqual(d["end"]["next_view"]["next"],"cancelled")
        early=self.data["cancel_early"]
        self.assertEqual(early["end"]["goal"]["satisfied"],[])
        self.assertEqual(early["end"]["goal"]["effects"]["note"]["available"],0)

    def test_ledger_loss(self):
        def check(f):
            f.change("binding")
            v=f.call("view",job=f.job)
            for d in v["goal"]["effects"].values():
                self.assertIsNone(d["authorized"])
                self.assertEqual(d["available"],0)
                self.assertEqual(d["permission"],"unverified")
        run(Check,check)

    def test_rollback(self):
        def check(f):
            m=dict(request="withdraw",call="take_back",job=f.job,with_view=True)
            with closing(service.record(f.svc.db)) as c:
                c.execute("""create trigger rollback_view before insert on calls when new.request='withdraw'
                             begin select raise(abort,'test failed receipt'); end""")
                with self.assertRaises(sqlite3.IntegrityError):f.svc.call(m)
                c.execute("drop trigger rollback_view")
            self.assertEqual(f.call("view",job=f.job)["goal"]["effects"]["archive"]["available"],1)
            r=f.svc.call(m)
            self.assertEqual(r["next_view"]["phase"],"stopped")
            self.assertEqual(r["goal"]["effects"]["archive"]["permission"],"revoked")
            self.assertEqual(f.svc.call(m),r)
            self.assertFalse(f.svc.call(m|dict(with_view=False))["ok"])
        run(Check,check)

    def test_view_flag(self):
        def check(f):
            for flag in (1,0,"true",{},None):
                self.assertFalse(f.call("cancel",job=f.job,with_view=flag)["ok"])
            self.assertEqual(f.call("view",job=f.job)["next_view"]["phase"],"ready")
        run(Check,check)


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
