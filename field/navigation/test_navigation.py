"""Validate queue admission and conditional page observations. No browser started."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import unittest
from replay import CASES, HERE, Quiet, receipt, service, offline
import navigation as nav


def entry(i,label):
    return dict(id=i,url="https://example.test/"+label)


def view(*entries):
    return dict(entries=list(entries),currentIndex=len(entries)-1)


START=entry(10,"results")
END=entry(11,"to1")
OPTIONS=[[entry(i,"to"+str(i))["url"],"Choice "+str(i),None,"",False,None,""] for i in (1,2)]
BEFORE=view(START)
AFTER=view(START,END)
TARGET="target-1"


class Binding(unittest.TestCase):
    def setUp(self):
        self.route=nav.receipt(TARGET,BEFORE,AFTER,OPTIONS,1,END["url"])

    def test_valid(self):
        self.assertTrue(nav.valid(dict(picked=1,of=2,at=END["url"],route=self.route)))
        nav.check(self.route,TARGET,AFTER)
        nav.check(self.route,TARGET,BEFORE,OPTIONS)

    def test_before_back(self):
        for other in (view(END),view(START,entry(12,"to1")),view(START,entry(11,"other")),
                      view(entry(9,"results"),END),view(entry(10,"similar"),END)):
            with self.assertRaises(ValueError):nav.check(self.route,TARGET,other)
        with self.assertRaises(ValueError):nav.check(self.route,"another-tab",AFTER)

    def test_before_click(self):
        for index,newval in enumerate(("https://example.test/changed","new", "new","_blank",True,"true","new")):
            for i in range(2):
                opts=[x[:] for x in OPTIONS]
                opts[i][index]=newval
                with self.assertRaises(ValueError):nav.check(self.route,TARGET,BEFORE,opts)
        for other in (OPTIONS[::-1],OPTIONS[:1],OPTIONS+OPTIONS[:1]):
            with self.assertRaises(ValueError):nav.check(self.route,TARGET,BEFORE,other)
        with self.assertRaises(ValueError):nav.check(self.route,"new-tab",BEFORE,OPTIONS)
        with self.assertRaises(ValueError):nav.check(self.route,TARGET,view(entry(18,"results")),OPTIONS)

    def test_ineligible(self):
        for altered in (OPTIONS[:1], OPTIONS[:1]*2, OPTIONS+[OPTIONS[0]], [[],[]],None):
            self.assertIsNone(nav.receipt(TARGET,BEFORE,AFTER,altered,1,END["url"]))
        for h in (view(END),view(entry(100,"results"),END),view(START,entry(21,"other"),END)):
            self.assertIsNone(nav.receipt(TARGET,BEFORE,h,OPTIONS,1,END["url"]))
        self.assertIsNone(nav.receipt(TARGET,BEFORE,AFTER,OPTIONS,2,END["url"]))

    def test_results(self):
        before,after=[json.loads((HERE/(k+".json")).read_text()) for k in ("before","after")]
        self.assertEqual(set(before),set(CASES))
        self.assertEqual(set(after),set(CASES))
        self.assertEqual(sum(bool(x["queue"]) and not x["correct"] for x in before.values()),15)
        self.assertEqual(sum(x["report_change"] and not x["correct"] for x in before.values()),2)
        self.assertTrue(all(x["correct"] for x in after.values()))
        self.assertEqual([k for k,v in after.items() if v["accepted"]],["two","second","report_only"])

    def test_ambiguity_cost(self):
        before,after=[json.loads((HERE/("questions-"+name+".json")).read_text()) for name in ("before","after")]
        self.assertEqual(len(after["rows"]),17)
        self.assertEqual(before["question_as_search_text"],{"queued":3})
        self.assertEqual(after["question_as_search_text"],{"ask":3})
        self.assertEqual(sum(r["plain"]=="queued" for r in after["rows"]),14)
        for left,right in zip(before["rows"],after["rows"],strict=True):
            self.assertEqual((left["words"],left["plain"]),(right["words"],right["plain"]))
            self.assertEqual(left["plain"],left["question"])
            self.assertEqual(right["question"],"ask" if right["plain"]=="queued" else "ignore")

    def test_job_races(self):
        old=json.loads((HERE.parent/"handoff/jobs-after.json").read_text())
        new=json.loads((HERE/"handoff.json").read_text())
        self.assertEqual(new["Voice"],old["Voice"])
        for name,d in old["Stream"].items():
            v=new["Stream"][name]
            if name in ("pick_during_read","yes_during_read"):
                self.assertEqual((v["a"],v["b"]),(d["a"],d["b"]))
                self.assertEqual(v["trace"],[["choose","A",False]])
                self.assertEqual(v["response"],"refused")
            else:
                self.assertEqual(d,v)

    def test_types(self):
        for steps in (None, [], [[]], [["click",True]], [["click",0]], [["scroll",1]],
                      [["go",{}]], [["search"," "]], [["back",1]], [["click",1.2]], [["open_app"]]):
            self.assertFalse(nav.supported(steps))
        self.assertTrue(nav.supported([["go","example.test"],["search","moon"],["click",-1]]))


class Queue(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(d.cleanup)
        self.db=str(Path(d.name)/"queue")
        self.svc=Quiet(self.db)
        self.now=100
        self.svc.turn_time=lambda:self.now
        self.n=0
        self.c=service.record(self.db)
        self.addCleanup(self.c.close)

    def call(self,op,**fields):
        self.n+=1
        return self.svc.call(dict(call=op,request=str(self.n),**fields))

    def take(self):
        with service.Tx(self.c):
            return nav.take(self.c,self.svc.runtime,service.stop_epoch(self.c),self.now)

    def settle(self,i,state,note=""):
        self.c.execute("update doing set state=?,note=? where id=?",(state,note,i))

    def prior(self):
        result=self.call("do",steps=[["click",1]])
        row,route=self.take()
        self.assertIsNone(route)
        self.settle(row["id"],"done",json.dumps(receipt()))
        return result["selection"]

    def test_capability(self):
        selection=self.prior()
        for x in (None,{},selection|dict(id=True),selection|dict(ticket="other")):
            self.assertFalse(self.call("other",selection=x)["ok"])
        self.assertTrue(self.call("other",selection=selection)["ok"])
        self.assertFalse(self.call("other",selection=selection)["ok"])
        for step in (["back"],["click",2]):
            row,route=self.take()
            self.assertEqual(json.loads(row["step"]),step)
            self.assertEqual(route,receipt()["route"])
            self.settle(row["id"],"done")
        self.assertIsNone(self.take())

    def test_competing_requests(self):
        selection=self.prior()
        gate=Barrier(8)
        def send(i):
            gate.wait(timeout=8)
            msg=dict(call="other",selection=selection,request="stream-"+str(i))
            return msg,self.svc.call(msg)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(send,range(8)))
        [(winner,result)]=[(m,r) for m,r in results if r["ok"]]
        self.assertEqual(self.svc.call(winner),result)
        self.assertEqual(len(self.call("doing")["steps"]),3)

    def test_expiry(self):
        x=self.prior()
        self.now=99
        self.assertFalse(self.call("other",selection=x)["ok"])
        self.now=100+nav.WINDOW_NS
        self.assertFalse(self.call("other",selection=x)["ok"])

    def test_replacement(self):
        x=self.prior()
        replacement=Quiet(self.db)
        replacement.turn_time=self.svc.turn_time
        self.assertFalse(replacement.call(dict(request="replacement",call="other",selection=x))["ok"])
        self.assertTrue(self.call("other",selection=x)["ok"])
        self.svc=replacement
        self.assertIsNone(self.take())

    def test_between_steps(self):
        self.call("other",selection=self.prior())
        row,_=self.take()
        self.settle(row["id"],"done")
        self.now+=nav.WINDOW_NS
        self.assertIsNone(self.take())
        self.assertEqual(self.call("doing")["steps"][-1]["state"],"dropped")

    def test_during_back(self):
        self.call("other",selection=self.prior())
        row,_=self.take()
        self.call("do",steps=[["go","example.test"]])
        self.assertEqual(self.call("halt",final=False)["stopped"],2)
        self.settle(row["id"],"done")
        self.assertIsNone(self.take())
        self.assertEqual([x["state"] for x in self.call("doing")["steps"]],["done","done","stopped","stopped"])

    def test_dependencies(self):
        for failed in ("not done","unknown","stopped"):
            a=self.call("do",steps=[["go","example.test"],["search","one"]])
            self.call("do",steps=[["click",1]])
            b=self.call("do",steps=[["open_browser"],["go","example.test"]])
            row,_=self.take()
            self.assertEqual(row["id"],a["ids"][0])
            self.settle(row["id"],failed)
            for i in b["ids"]:
                row,_=self.take()
                self.assertEqual(row["id"],i)
                self.settle(i,"done")
            self.assertIsNone(self.take())
            self.assertEqual([x["state"] for x in self.call("doing")["steps"]][-5:],
                             [failed,"dropped","dropped","done","done"])

    def test_unknown_back(self):
        self.call("other",selection=self.prior())
        row,_=self.take()
        self.settle(row["id"],"unknown")
        self.assertIsNone(self.take())
        self.assertEqual(self.call("doing")["steps"][-1]["state"],"dropped")

    def test_migration(self):
        self.c.execute("""insert into doing(step,state) values('["click",1]','waiting')""")
        self.assertIsNone(self.take())
        self.assertEqual(self.call("doing")["steps"][-1]["state"],"dropped")


if __name__=="__main__":
    sys.addaudithook(offline)
    unittest.main()
