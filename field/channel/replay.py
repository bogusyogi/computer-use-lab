"""Cross-channel schedules on inert jobs. The old stream receives an untagged final."""
from contextlib import closing
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"navigation"))
from replay import Quiet, receipt, service, offline, GOAL, CLICK, OTHER, Stream, Scenario, run

OLD=("pair_replaced","pair_after_stop","page_to_report","report_to_page","job_to_job",
     "same_approval","cancel_new_job","after_stop","new_question")
KEEP=("page","report","hush","fresh_page","fresh_report")
CASES=OLD+KEEP


class Schedule(Scenario):
    def page(self):
        self.stream=Stream(self.call,GOAL)
        r=self.stream.sentence(CLICK)
        assert r["ok"]
        self.selection=r["selection"]
        with closing(service.record(self.svc.db)) as c:
            c.execute("update doing set state='done',note=? where id=?",
                      (json.dumps(receipt()),r["ids"][-1]))
        self.surface="page"

    def report(self):
        self.stream=Stream(self.call,GOAL)
        job=self.call("begin",goal=GOAL|dict(report="report"))["job"]
        self.stream.job=self.caller.job=job
        self.jobs.append(job)
        self.worker()
        self.question=self.stream.sentence("The first one.")
        assert self.question["ok"]
        self.surface="report"

    def open_turn(self):
        self.stream.event(dict(kind="draft",text="No"))

    def deliver(self,words):
        return self.stream.event(dict(kind="final",text=words))

    def state(self):
        jobs=[]
        for j in self.jobs:
            r=self.call("status",job=j)
            assert not r["steps"]
            jobs.append((r["state"],r["generation"],r["pick"]))
        return jobs

    def execute(self):
        self.jobs=[]
        self.svc=Quiet(self.svc.db)
        k=self.when
        if k in ("page","pair_replaced","pair_after_stop","page_to_report","fresh_report"):self.page()
        else:self.report()
        self.open_turn()
        if k in ("pair_after_stop","after_stop"):self.call("halt",final=False)
        if k in ("pair_replaced","pair_after_stop","report_to_page","fresh_page"):self.page()
        if k in ("page_to_report","job_to_job","same_approval","cancel_new_job","fresh_report"):self.report()
        if k=="hush":self.call("hush",job=self.jobs[-1],final=False)
        if k in ("after_stop","new_question"):
            self.question=self.stream.sentence("The first one.")
            assert self.question["ok"]
        if k in ("fresh_page","fresh_report"):self.open_turn()
        before=self.state()
        i=len(self.call("doing")["steps"])
        words={"same_approval":"Yes, archive the Sales one.","cancel_new_job":"Cancel it.",
               "after_stop":"Yes.","new_question":"Yes."}.get(k,OTHER)
        self.deliver(words)
        after=self.state()
        pairs=[x["step"] for x in self.call("doing")["steps"][i:]]
        changed=sum(x!=y for x,y in zip(before,after,strict=True))
        want=1 if k in KEEP and self.surface=="report" else 0
        expected=[["back"],["click",2]] if k in KEEP and self.surface=="page" else []
        right=(changed==want and pairs==expected and (not want or after[-1]==("confirm",3,1)))
        assert not self.archives and not self.notes
        return dict(job_changes=changed,steps=len(pairs),correct=right)


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({k:run(Schedule,k) for k in CASES},indent=1))
