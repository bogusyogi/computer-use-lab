"""No network access, browser, or action. Test lab correlation with fake transport."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
import json
import unittest
import sys

from claims import HERE, offline
from archive_receipt import Receiver, identifier, matches, HEADER
from dispatch import SinglePost, digest


def operation(**change):
    job=dict(id="job",generation=1,goal='{"site":"fixture"}')
    item=dict(id="r18",name="Report",by="Finance",ref="B")
    return identifier(digest(dict(job,id=change.get("job","job"),generation=change.get("gen",1)),
                             dict(item,ref=change.get("ref","B")),change.get("doc","notes")))


class InMemory:
    def __init__(self,provider):
        self.provider=provider
        self.request=SimpleNamespace(url="https://fixture.invalid/archive/r18?press=1-100",
                                     method="POST",post_data_buffer=None)
        self.count=0
        self.holds=0

    def fetch(self,**options):
        assert options["max_retries"]==options["max_redirects"]==0
        assert list(options["headers"])==[HEADER]
        self.count+=1
        self.provider.submit("r18",options["headers"][HEADER])
        return SimpleNamespace(status=200)

    def fulfill(self,response):
        assert response.status==200

    def abort(self):
        self.holds+=1


class Receipts(unittest.TestCase):
    def test_correlate(self):
        r=Receiver()
        op=operation()
        wire=InMemory(r)
        gate=SinglePost("https://fixture.invalid/archive/r18",op)
        gate(wire)
        gate(wire)
        self.assertEqual((wire.count,wire.holds),(1,1))
        self.assertTrue(matches(*r.inspect("r18"),op))
        self.assertFalse(matches(*r.inspect("r17"),op))
        for change in (dict(ref="C"),dict(gen=2),dict(doc="new"),dict(job="second")):
            self.assertFalse(matches(*r.inspect("r18"),operation(**change)))
        self.assertFalse(r.submit("r17",op))

    def test_unbound_control(self):
        r=Receiver()
        self.assertTrue(r.submit("r18",None))
        self.assertFalse(matches(*r.inspect("r18"),operation()))
        self.assertFalse(r.submit("r18",operation()))
        self.assertFalse(r.submit("r17","other"))
        self.assertEqual(r.log,["r18"])

    def test_concurrent_receipt_and_cold_view(self):
        r=Receiver()
        gate=Barrier(8,timeout=5)
        def deliver(i):
            gate.wait()
            return r.submit("r18",operation(job=str(i)))
        with ThreadPoolExecutor(8) as pool:
            outcomes=list(pool.map(deliver,range(8)))
        self.assertEqual(sum(outcomes),1)
        winner=operation(job=str(outcomes.index(True)))
        self.assertTrue(matches(*r.inspect("r18"),winner))
        r.restore_view()
        self.assertFalse(matches(*r.inspect("r18"),winner))
        self.assertFalse(r.submit("r18",operation(job="retry")))
        self.assertEqual(r.log,["r18"])

    def test_schedules(self):
        before,after=(json.loads((HERE/(k+".json")).read_bytes()) for k in ("before","after"))
        self.assertEqual(len(after),13)
        self.assertEqual(after.keys(),before.keys())
        self.assertEqual(sum(r[-1]["notes"] and not r[-1]["ours"] for r in before.values()),6)
        for k,rows in after.items():
            final=rows[-1]
            self.assertLessEqual(final["dispatches"],1)
            self.assertEqual(final["dispatches"],rows[0]["dispatches"])
            if k in ("clean","after","late"):
                self.assertEqual((final["ours"],final["notes"],final["state"]),(1,1,"done"))
            else:
                self.assertEqual((final["notes"],final["state"]),(0,"stopped"))
                expected="not sent" if k in ("preexisting","no_precondition","refused_then_foreign") else "unknown"
                self.assertEqual(final["archive"],expected)
                if k in ("preexisting","no_precondition","before_then_foreign"):
                    self.assertEqual(final["dispatches"],0)
        self.assertEqual(after["refused_then_foreign"][-1]["reads"],0)


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
