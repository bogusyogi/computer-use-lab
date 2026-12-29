"""No browser. Simulate prior receipts in the real task queue and observe new admissions."""
from contextlib import closing
import json
import hashlib
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"listener"))
from legacy import run, Scenario, service, offline, Stream
from cancel import Manual

GOAL=dict(site="fixture",document="notes")
CLICK="Open the first result."
OTHER="No, the other one."
CASES=("two","second","three","different_caller","unbound","external_stop","local_stop",
       "newer_failed","newer_unknown","newer_stopped","still_running","old_format",
       "invalid_pick","invalid_count","question","misheard_question","report_only",
       "job_approved","job_cancelled","job_and_page","report_during_lookup","late_report",
       "page_then_report")


def receipt(picked=1,count=2):
    return dict(picked=picked,of=count,at="https://example.test/to"+str(picked),
                route=dict(version=1,target="target-1",origin=101,landed=103,
                           before="1"*64,after=hashlib.sha256(json.dumps("https://example.test/to"+str(picked)).encode()).hexdigest(),options="3"*64))


class Quiet(Manual):
    def hands(self,c):
        pass


class Replay(Scenario):
    def change(self,step,state,note):
        with closing(service.record(self.svc.db)) as c:
            c.execute("update doing set state=?,note=? where id=?",(state,json.dumps(note),step))

    def page(self,stream):
        i=2 if self.when=="second" else 1
        a=stream.sentence(CLICK if i==1 else "Open the second result.")
        assert a["ok"]
        n=receipt(i,3 if self.when=="three" else 2)
        if self.when=="old_format":del n["route"]
        if self.when=="invalid_pick":n["picked"]=0
        if self.when=="invalid_count":n["of"]=2.0
        self.change(a["ids"][-1],"running" if self.when=="still_running" else "done",n)

    def setup_report(self,stream):
        job=self.call("begin",goal=GOAL|dict(report="report"))["job"]
        stream.job=self.caller.job=job
        if self.when=="report_during_lookup":return
        self.worker()
        assert stream.sentence("The Sales team." if self.when=="page_then_report" else "The first one.")["ok"]
        if self.when in ("job_approved","late_report"):assert stream.sentence("Yes.")["ok"]
        if self.when=="job_cancelled":assert stream.sentence("Cancel.")["ok"]

    def execute(self):
        case=self.when
        self.svc=Quiet(self.svc.db)
        s=Stream(self.call,GOAL)
        if case=="page_then_report":self.page(s)
        if case.startswith(("job_","report_")) or case in ("late_report","page_then_report"):
            self.setup_report(s)
        if case not in ("report_only","page_then_report"):
            self.page(Stream(self.call,GOAL) if case in ("different_caller","late_report","report_during_lookup") else s)
        if case=="external_stop":self.call("halt",final=False)
        if case=="local_stop":s.event(dict(kind="kws",word="ZEPHYR_STOP"))
        if case.startswith("newer_"):
            step=self.call("do",steps=[["go","example.test"]])["ids"][-1]
            self.change(step,dict(newer_unknown="unknown",newer_stopped="stopped",newer_failed="not done")[case],"")
        before=len(self.call("doing")["steps"])
        q=self.call("status",job=s.job) if s.job else None
        words={"question":"The other one?", "misheard_question":"I meant the other one?"}.get(case,OTHER)
        result=self.call("other") if case=="unbound" else s.sentence(words)
        page=[x["step"] for x in self.call("doing")["steps"][before:]]
        r=self.call("status",job=s.job) if s.job else None
        change=(r["generation"]-q["generation"]) if q else 0
        wanted=[["back"],["click",2 if case=="two" else 1]] if case in ("two","second") else []
        expected=1 if case=="report_only" else 0
        assert not self.notes and not self.archives
        return dict(queue=page,report_change=change,accepted=(result or {}).get("ok",False),
                    correct=(page==wanted and change==expected and (not expected or r["pick"]==1)))


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({k:run(Replay,k) for k in CASES},indent=1))
