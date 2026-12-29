"""An inert recognizer and a real request ledger. Never open a browser or a microphone."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import sqlite3
import sys
from threading import Barrier
import unittest
from legacy import HERE, Scenario, offline, run, service
from cancel import Manual
from listener import Listener, MAX_NS

FIRST="The first one."
SECOND="The second one."
YES="Yes, archive the Sales one."


class Fixture(Scenario):
    def begin(self):
        job=self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.caller.job=job
        self.worker()   # stop after the report lookup
        return job

    def view(self,job=None):
        return self.call("status",job=job or self.job)

    def submit(self,words):
        return self.listener.final(self.listener.onset(),words)

    def cmd(self,tag,name,**fields):
        return dict(call="choose",job=self.job,which=0,turn=tag,final=True,request=name) | fields

    def execute(self):
        self.job=self.begin()
        self.listener=Listener(self.svc,self.job)
        self.when(self)
        assert not self.archives and not self.notes
        with closing(service.record(self.svc.db)) as c:
            for table in ("doing","steps"):
                assert not c.execute("select 1 from "+table).fetchone()


class Turns(unittest.TestCase):
    def test_legacy(self):
        before,after=[json.loads((HERE/(name+".json")).read_text()) for name in ("before","after")]
        for k in ("plain","interrupt","cancel"):
            self.assertEqual(before[k],after[k])
        for k in ("late_yes","late_correction","external_stop","during_read"):
            self.assertTrue(before[k]["accepted"])
            self.assertEqual(after[k]["state"],"confirm")
            self.assertEqual((after[k]["generation"],after[k]["pick"],after[k]["accepted"]),(2,0,False))

    def test_retained(self):
        def check(f):
            self.assertTrue(f.submit(FIRST)["ok"])
            self.assertEqual(f.submit("Where are we?")["state"],"confirm")
            self.assertTrue(f.submit(YES)["ok"])
            self.assertEqual(f.view()["state"],"ready")
            self.assertTrue(f.submit("Take that back.")["ok"])
            self.assertTrue(f.submit("Cancel it.")["ok"])
            self.assertEqual(f.view()["state"],"cancelled")
        run(Fixture,check)

    def test_transfer(self):
        def check(f):
            receipt=f.submit(FIRST)
            old=f.listener
            tag=old.onset()
            f.listener=Listener(f.svc,f.job)
            self.assertFalse(old.final(tag,"Cancel.")["ok"])
            self.assertIsNone(old.onset())
            self.assertTrue(f.listener.voice.inherit_choice(receipt))
            self.assertFalse(f.submit(YES)["ok"])
            self.assertEqual(f.submit("No, the other one.")["item"]["id"],"r18")
            self.assertTrue(f.submit("Yes, archive the Finance one.")["ok"])
            self.assertEqual(f.view()["state"],"ready")
        run(Fixture,check)

    def test_identical_jobs(self):
        def check(f):
            old=f.listener
            tag=old.onset()
            other=f.begin()
            new=Listener(f.svc,other)
            self.assertFalse(new.final(tag,SECOND)["ok"])
            self.assertFalse(old.final(tag,FIRST)["ok"])
            tag=new.onset()
            self.assertFalse(f.svc.call(f.cmd(tag,"wrongjob"))["ok"])
            self.assertFalse(new.final(tag,FIRST)["ok"])
            self.assertTrue(new.final(new.onset(),SECOND)["ok"])
            self.assertEqual((f.view()["pick"],f.view(other)["pick"]),(None,1))
        run(Fixture,check)

    def test_restart(self):
        def check(f):
            old=f.listener
            tag=old.onset()
            replacement=Manual(f.svc.db)
            self.assertFalse(replacement.call(f.cmd(tag,"r"))["ok"])
            new=Listener(replacement,f.job)
            self.assertIsNone(old.onset())
            self.assertFalse(old.final(tag,"Hush.")["ok"])
            self.assertTrue(new.final(new.onset(),FIRST)["ok"])
            self.assertEqual(f.view()["generation"],2)
        run(Fixture,check)

    def test_supersede(self):
        def check(f):
            l=f.listener
            first,new=l.onset(),l.onset()
            self.assertFalse(l.final(first,"Cancel.")["ok"])
            l.abandon(first)
            self.assertTrue(l.final(new,FIRST)["ok"])
            self.assertFalse(l.final(new,SECOND)["ok"])
            self.assertEqual(f.view()["pick"],0)
        run(Fixture,check)

    def test_ambiguous_or_abandoned(self):
        def check(f):
            l=f.listener
            tag=l.onset()
            l.abandon(tag)
            self.assertFalse(l.final(tag,FIRST)["ok"])
            for words in ("Which report?",FIRST+"?", "Open the Northwind report, archive it, and save its reference in my Northwind notes.", [], "x"*513):
                tag=l.onset()
                self.assertFalse(l.final(tag,words)["ok"])
                self.assertFalse(l.final(tag,FIRST)["ok"])
            self.assertEqual(f.view()["state"],"choose")
        run(Fixture,check)

    def test_changed_prompt(self):
        def check(f):
            f.submit(FIRST)
            tag=f.listener.onset()
            f.call("choose",job=f.job,which=1)
            f.call("choose",job=f.job,which=0)
            self.assertFalse(f.listener.final(tag,YES)["ok"])
            self.assertEqual((f.view()["generation"],f.view()["state"]),(4,"confirm"))
        run(Fixture,check)

    def test_stop(self):
        def check(f):
            for final in (FIRST, "Hush.", "Cancel.", "Where are we?"):
                tag=f.listener.onset()
                f.call("halt",final=False)
                self.assertFalse(f.listener.final(tag,final)["ok"])
            self.assertTrue(f.submit(FIRST)["ok"])
            tag=f.listener.onset()
            f.call("halt",final=False)
            self.assertFalse(f.listener.final(tag,YES)["ok"])
            self.assertFalse(f.submit(YES)["ok"])
            self.assertTrue(f.submit(FIRST)["ok"])
            self.assertTrue(f.submit(YES)["ok"])
            self.assertEqual(f.view()["state"],"ready")
        run(Fixture,check)

    def test_deadlines(self):
        def check(f):
            now=100
            f.svc.turn_time=lambda:now
            for n in (None,False,0,-1,1.2,MAX_NS+1):
                with self.assertRaises(ValueError):
                    f.listener.onset(n)
            for delta in (10,11,-1):
                tag=f.listener.onset(10)
                now+=delta
                self.assertFalse(f.listener.final(tag,FIRST)["ok"])
                self.assertFalse(f.svc.call(f.cmd(tag,"retry"+str(delta)))["ok"])
            tag=f.listener.onset(10)
            now+=9
            self.assertTrue(f.listener.final(tag,FIRST)["ok"])
            self.assertEqual(f.view()["generation"],2)
        run(Fixture,check)

    def test_at_mutation(self):
        for change in ("stop","replace","expire","newer","pick"):
            def check(f):
                now=100
                f.svc.turn_time=lambda:now
                old=f.listener
                def interleave(call,**fields):
                    nonlocal now
                    reply=old.forward(call,**fields)
                    if call=="status":
                        if change=="stop":f.call("halt",final=False)
                        if change=="replace":f.listener=Listener(f.svc,f.job)
                        if change=="expire":now+=MAX_NS
                        if change=="newer":f.new=old.onset()
                        if change=="pick":f.call("choose",job=f.job,which=1)
                    return reply
                old.voice.c=interleave
                self.assertFalse(f.submit(FIRST)["ok"])
                self.assertEqual(f.view()["pick"],1 if change=="pick" else None)
                if change=="newer":
                    old.voice.c=old.forward
                    self.assertTrue(old.final(f.new,SECOND)["ok"])
            with self.subTest(change=change):run(Fixture,check)

    def test_single_use(self):
        def check(f):
            tag=f.listener.onset()
            gate=Barrier(8)
            def propose(i):
                msg=f.cmd(tag,"voice-"+str(i),which=i%2)
                gate.wait(timeout=8)
                return msg,f.svc.call(msg)
            with ThreadPoolExecutor(max_workers=8) as pool:
                answers=list(pool.map(propose,range(8)))
            [(winner,receipt)]=[(m,a) for m,a in answers if a["ok"]]
            self.assertEqual(f.svc.call(winner),receipt)
            self.assertFalse(f.svc.call(winner|dict(which=1-winner["which"]))["ok"])
            self.assertEqual((f.view()["generation"],f.view()["pick"]),(2,winner["which"]))
        run(Fixture,check)

    def test_drafts_and_wrong_operations(self):
        def check(f):
            l=f.listener
            tag=l.onset()
            self.assertFalse(f.svc.call(f.cmd(tag,"draft",final=False))["ok"])
            self.assertTrue(l.final(tag,FIRST)["ok"])
            for i,extra in enumerate((dict(final=1),dict(call="resume"),dict(call="other"))):
                tag=l.onset()
                self.assertFalse(f.svc.call(f.cmd(tag,"op-"+str(i),**extra))["ok"])
                self.assertFalse(l.final(tag,YES)["ok"])
            self.assertEqual(f.view()["state"],"confirm")
        run(Fixture,check)

    def test_atomic_receipt(self):
        def check(f):
            msg=f.cmd(f.listener.onset(),"transaction")
            with closing(service.record(f.svc.db)) as c:
                c.execute("""create trigger interrupt_receipt before insert on calls
                             when new.request='transaction' begin select raise(abort,'interrupted'); end""")
                with self.assertRaises(sqlite3.IntegrityError):f.svc.call(msg)
                c.execute("drop trigger interrupt_receipt")
            self.assertEqual(f.view()["generation"],1)
            self.assertTrue(f.svc.call(msg)["ok"])
            self.assertFalse(f.svc.call(msg|dict(request="another"))["ok"])
            self.assertEqual(f.view()["generation"],2)
        run(Fixture,check)

    def test_read_snapshot(self):
        def check(f):
            class Read(Manual):
                def report(self,c,job):
                    f.call("halt",final=False)
                    return super().report(c,job)
            during=Read(f.svc.db).call(dict(call="status",job=f.job))
            self.assertEqual((during["stop_epoch"],during["speech"][-1]["state"]),(0,"playing"))
            after=f.view()
            self.assertEqual((after["stop_epoch"],after["speech"][-1]["state"]),(1,"stopped"))
        run(Fixture,check)


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
