"""Exercise competing host-bound channels with disabled jobs."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import sys
from threading import Barrier
import unittest
from paired import Bound, run, offline, Listener, PageCorrection
from field.channel.replay import HERE, OLD, KEEP, Quiet, OTHER, service, receipt
from navigation import WINDOW_NS


class Client(Bound):
    def execute(self):
        self.jobs=[]
        self.svc=Quiet(self.svc.db)
        self.when(self)
        assert not self.notes and not self.archives
        with closing(service.record(self.svc.db)) as c:
            assert not c.execute("select 1 from steps").fetchone()


class Channels(unittest.TestCase):
    def test_paired(self):
        before,after=[json.loads((HERE/(stem+".json")).read_text()) for stem in ("before","after")]
        self.assertEqual(set(before),set(OLD+KEEP))
        self.assertEqual(set(before),set(after))
        for k in OLD:
            self.assertFalse(before[k]["correct"])
            self.assertEqual(after[k],dict(job_changes=0,steps=0,correct=True))
        for k in KEEP:
            self.assertTrue(before[k]["correct"])
            self.assertEqual(after[k],before[k])

    def test_new_owner_can_approve(self):
        def check(f):
            f.report()
            former=f.current.onset()
            f.report()
            new=f.current.onset()
            self.assertFalse(f.current.final(former,"Yes.")["ok"])
            self.assertTrue(f.current.final(new,"Yes.")["ok"])
            self.assertEqual(f.state(),[("confirm",2,0),("ready",2,0)])
        run(Client,check)

    def test_status_bound_at_release(self):
        def check(f):
            f.report()
            former=f.current
            def forward(call,**fields):
                result=former.forward(call,**fields)
                if call=="status":f.page()
                return result
            former.voice.c=forward
            r=former.final(former.onset(),"Any progress?")
            self.assertFalse(r["ok"])
            self.assertTrue(set(r).isdisjoint({"answer","steps","job","speech"}))
            self.assertIsNone(former.onset())
            self.assertTrue(f.current.final(f.current.onset(),OTHER)["ok"])
        run(Client,check)

    def test_status_content(self):
        def check(f):
            f.report()
            ch=f.current
            for words in ("Any progress?", "Where are we?", "Yes.", "Yes.", "Cancel.", "Any news?"):
                r=ch.final(ch.onset(),words)
                self.assertTrue(r["ok"])
                if "steps" in r:
                    self.assertEqual(set(r),{"ok","answer","steps","state","job","generation"})
                    self.assertNotIn("Sales",r["answer"])
            self.assertEqual(f.state()[0][0],"cancelled")
            self.assertIn("cancelled",r["answer"])
        run(Client,check)

    def test_unrelated_commands(self):
        def check(f):
            f.page()
            ch=f.current
            for text in ("Yes.","Cancel.","Go to Wikipedia.","Open the second result.",
                         "I meant the other one?","Any news?","So much rain today.",
                         "Open the Northwind report, archive it, and save its reference in my Northwind notes."):
                tag=ch.onset()
                self.assertFalse(ch.final(tag,text)["ok"])
                self.assertFalse(ch.final(tag,OTHER)["ok"])
            self.assertEqual(len(f.call("doing")["steps"]),1)
            self.assertTrue(ch.final(ch.onset(),OTHER)["ok"])
            self.assertIsNone(ch.onset())
        run(Client,check)

    def test_proof_changed_at_same_index(self):
        def check(f):
            f.page()
            ch=f.current
            old=ch.onset()
            with closing(service.record(f.svc.db)) as c:
                other=receipt()
                other["route"]["target"]="target-2"
                c.execute("update doing set note=? where id=?",(json.dumps(other),f.selection["id"]))
            self.assertFalse(ch.final(old,OTHER)["ok"])
            self.assertEqual(len(f.call("doing")["steps"]),1)
        run(Client,check)

    def test_handoff_during_proposal(self):
        def check(f):
            f.page()
            old=f.current
            forward=old.forward
            def handoff(call,**fields):
                f.report()
                return forward(call,**fields)
            old.forward=handoff
            self.assertFalse(old.final(old.onset(),OTHER)["ok"])
            self.assertEqual(len(f.call("doing")["steps"]),1)
            self.assertTrue(f.current.final(f.current.onset(),"Yes.")["ok"])
        run(Client,check)

    def test_expired_pair(self):
        def check(f):
            now=1
            f.svc.turn_time=lambda:now
            f.page()
            ch=f.current
            now+=WINDOW_NS-1
            tag=ch.onset()
            now+=1
            self.assertFalse(ch.final(tag,OTHER)["ok"])
            self.assertIsNone(ch.onset())
            with self.assertRaises(ValueError):PageCorrection(f.svc,f.selection)
        run(Client,check)

    def test_wrong_domain(self):
        def check(f):
            f.report()
            j=f.jobs[-1]
            f.page()
            t=f.current.onset()
            self.assertFalse(f.call("cancel",job=j,turn=t,final=True)["ok"])
            self.assertFalse(f.current.final(t,OTHER)["ok"])
            ch=Listener(f.svc,j)
            self.assertFalse(f.call("other",selection=f.selection,turn=ch.onset(),final=True)["ok"])
            self.assertEqual(len(f.call("doing")["steps"]),1)
            self.assertEqual(f.state(),[("confirm",2,0)])
        run(Client,check)

    def test_concurrent_final(self):
        def check(f):
            f.page()
            tag=f.current.onset()
            b=Barrier(8)
            def final(_):
                b.wait(timeout=8)
                return f.current.final(tag,OTHER)["ok"]
            with ThreadPoolExecutor(max_workers=8) as pool:
                self.assertEqual(sum(pool.map(final,range(8))),1)
            self.assertEqual(len(f.call("doing")["steps"]),3)
        run(Client,check)


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
