from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
import json
import sqlite3
import sys
import unittest
from evidence import fixture, offline, SCOPE, URL, BODY, MESSAGE, EXPIRES, Receipt, HERE, FAULTS, NS


def simultaneous(fn,n=8):
    gate=Barrier(n)
    def run(i):
        gate.wait(timeout=8)
        return fn(i)
    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(run,range(n)))


class Guard(unittest.TestCase):
    def test_matrix(self):
        rows=json.loads((HERE/"evidence.json").read_text())
        self.assertEqual(len(rows),36)
        for position in ("wake","last_look"):
            self.assertEqual({r["change"] for r in rows if r["cut"]==position},set(FAULTS)|{"none"})
        for row in rows:
            positive=row["change"]=="none"
            self.assertEqual(row["old"],"held")
            self.assertEqual(row["issued"],2 if positive or row["cut"]=="last_look" else None)
            self.assertEqual(row["observed"],int(positive))
            self.assertEqual(row["fresh"],"accepted" if positive else "held")
            self.assertEqual(row["remaining"],2)

    def test_cannot_reopen(self):
        with fixture() as (host,q,sink):
            host.approval.issue(SCOPE,URL,MESSAGE,EXPIRES+300)
            host.budget.create(100)
            self.assertEqual(host.status()["remaining"],2)
            self.assertIsNone(host.approval.transfer())
            self.assertFalse(host.approval.claim(SCOPE,URL,BODY))
            self.assertFalse(host.budget.reserve())
            with self.assertRaises(ValueError):host.approval.transition("bound","given")
            with self.assertRaises(ValueError):host.enroll(SCOPE,URL,BODY)
            self.assertFalse(sink.receipts)
            self.assertTrue(host.approval.revoke())
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"held")
            self.assertEqual(host.record_request(1,"r"),"held")

    def test_stop(self):
        with fixture() as (host,q,sink):
            q.fresh()
            self.assertEqual(host.wake(1,"new"),2)
            host.stop()
            self.assertEqual(host.record_request(2,"r"),"held")
            self.assertEqual(host.submit(2,SCOPE,URL,BODY),"held")
            self.assertIsNone(host.wake(2,"next"))
            self.assertFalse(sink.receipts)
            self.assertEqual(host.status(),dict(state="revoked",epoch=2,stopped=True,remaining=0,active=False))

    def test_failed_transfer_retires_original(self):
        with fixture() as (host,q,sink):
            q.fresh()
            q.alter("observation_error")
            self.assertIsNone(host.wake(1,"new"))
            q.fresh()
            self.assertEqual(host.record_request(1,"r"),"held")
            self.assertEqual(host.record_request(2,"r"),"held")
            self.assertIsNone(host.wake(1,"another"))
            self.assertIsNone(host.wake(2,"old"))
            self.assertIsNone(host.wake(2,"new"))
            q.fresh("third")
            self.assertEqual(host.wake(2,"third"),3)
            self.assertEqual(host.submit(3,SCOPE,URL,BODY),"accepted")

    def test_mid_transfer_storage_failure(self):
        with fixture() as (host,q,sink):
            q.fresh()
            with host.write() as db:
                db.execute("""create trigger io before update on wake when new.active=1
                              begin select raise(abort,'fixture storage failure'); end""")
            with self.assertRaises(sqlite3.IntegrityError):host.wake(1,"new")
            self.assertEqual((host.status()["epoch"],host.status()["active"]),(2,False))
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"held")
            self.assertEqual(host.submit(2,SCOPE,URL,BODY),"held")
            self.assertFalse(sink.receipts)

    def test_owner_race(self):
        with fixture() as (host,q,sink):
            q.fresh()
            results=simultaneous(lambda i:host.wake(1,"new"))
            self.assertEqual(results.count(2),1)
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"held")
            results=simultaneous(lambda i:host.submit(2,SCOPE,URL,BODY))
            self.assertEqual(results.count("accepted"),1)
            self.assertEqual(results.count("held"),7)
            self.assertEqual(len(sink.receipts),1)

    def test_two_budget_slots(self):
        with fixture() as (host,q,sink):
            results=simultaneous(lambda i:host.record_request(1,"one"))
            self.assertEqual(results.count("counted"),1)
            self.assertEqual(results.count("already counted"),7)
            q.fresh()
            new=host.wake(1,"new")
            self.assertEqual(host.record_request(new,"one"),"already counted")
            self.assertEqual(host.record_request(1,"two"),"held")
            results=simultaneous(lambda i:host.record_request(new,str(i)))
            self.assertEqual(results.count("counted"),1)
            self.assertEqual(host.status()["remaining"],0)
            self.assertFalse(sink.receipts)

    def test_record_failure(self):
        with fixture() as (host,q,sink):
            with host.write() as db:
                db.execute("""create trigger lost before insert on wake_calls
                              begin select raise(abort,'fixture receipt failure'); end""")
            with self.assertRaises(sqlite3.IntegrityError):host.record_request(1,"one")
            self.assertEqual(host.status()["remaining"],2)
            with host.write() as db:db.execute("drop trigger lost")
            self.assertEqual(host.record_request(1,"one"),"counted")
            self.assertEqual(host.status()["remaining"],1)

    def test_receipt_after_stop(self):
        with fixture() as (host,q,sink):
            send=sink.submit
            def late(operation,binding):
                host.stop()
                send(operation,binding)
                raise TimeoutError
            sink.submit=late
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"unknown")
            self.assertEqual(host.status()["remaining"],0)
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"held")
            self.assertEqual(host.reconcile(),"accepted")
            self.assertTrue(host.status()["stopped"])
            self.assertEqual(len(sink.receipts),1)

    def test_only_matching_proof(self):
        with fixture() as (host,q,sink):
            original=sink.read
            sink.read=lambda op:None
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"unknown")
            for wrong in (None,True,Receipt("other",sink.receipts[0].binding),Receipt("one",b"wrong")):
                sink.read=lambda op:wrong
                self.assertEqual(host.reconcile(),"unknown")
                self.assertIsNone(host.wake(1,"replacement"))
                self.assertEqual(host.submit(1,SCOPE,URL,BODY),"held")
            sink.read=original
            self.assertEqual(host.reconcile(),"accepted")
            self.assertEqual(len(sink.receipts),1)

    def test_shape_and_contents(self):
        with fixture() as (host,q,sink):
            for key in SCOPE:
                self.assertEqual(host.submit(1,SCOPE|{key:"other"},URL,BODY),"held")
            self.assertEqual(host.submit(1,SCOPE,URL+"?changed",BODY),"held")
            self.assertEqual(host.submit(1,SCOPE,URL,BODY+b" "),"held")
            self.assertEqual(host.submit(True,SCOPE,URL,BODY),"held")
            self.assertFalse(sink.receipts)
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"accepted")

    def test_rollback_after_health_check(self):
        with fixture() as (host,q,sink):
            q.fresh()
            epoch=host.wake(1,"new")
            q.value=replace(q.value,elapsed_ns=q.value.elapsed_ns-1)
            self.assertEqual(host.submit(epoch,SCOPE,URL,BODY),"held")
            q.fresh()
            self.assertEqual(host.submit(epoch,SCOPE,URL,BODY),"held")
            self.assertFalse(host.status()["active"])

    def test_live_just_before_deadline(self):
        with fixture() as (host,q,sink):
            q.value=replace(q.value,wall_ns=EXPIRES*NS-1_000_000)
            self.assertEqual(host.submit(1,SCOPE,URL,BODY),"accepted")


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
