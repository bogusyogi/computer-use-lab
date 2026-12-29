"""State observations compete with provider attribution in inert report jobs."""
import contextlib
import json
import sys
from pathlib import Path
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"outcome"))
from cancel import Scenario, adapters, service, Planner, Manual, offline


class LostReply(Exception):
    pass


class Report(Scenario):
    def __init__(self,db,case):
        super().__init__(db,case,"")
        self.admission=None
        self.receipt="prior-operation" if case=="preexisting" else ""
        self.calls=0
        self.reads=0
        self.opened=0

    def bind_archive(self,operation):
        self.admission=operation

    def open(self,item):
        self.opened+=1
        if self.when=="no_precondition":
            return None
        return not bool(self.receipt)

    def archive(self,item,notify):
        self.calls+=1
        if self.when=="refused_then_foreign":
            return "not delivered","refused by provider"
        if self.when in ("foreign","read_timeout","late","wrong_shape","string","integer","unseen"):
            if self.when=="foreign":
                self.receipt="another"
            return "unknown","reply lost"
        self.archives.append(item["id"])
        self.receipt=self.admission or "unattributed"
        return "delivered",""

    def archived(self,item):
        self.reads+=1
        if self.when=="wrong_shape":
            return {"observed":False}
        if self.when=="string":
            return "unknown"
        if self.when=="integer":
            return 1
        if self.when=="read_timeout" and self.reads==1:
            raise TimeoutError()
        if self.when=="late" and self.reads==2:
            self.archives.append(item["id"])
            self.receipt=self.admission or "unattributed"
        # An upgraded adapter checks the bound receipt and the visible state.
        return bool(self.receipt) and (self.admission is None or self.receipt==self.admission)

    def hook(self,stage):
        if ((self.when=="after" and stage=="after_archive") or
            (self.when=="before_then_foreign" and stage=="sending_archive")):
            raise LostReply()

    def snap(self):
        q=self.call("status",job=self.caller.job)
        return dict(state=q["state"],archive=q["steps"].get("archive",{}).get("state"),
                    ours=len(self.archives),dispatches=self.calls,notes=len(self.notes),reads=self.reads,
                    speech=[s["text"] for s in q["speech"] if s["state"]=="playing"])

    def execute(self):
        self.caller.job=self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.worker()
        assert self.call("choose",job=self.caller.job,which=1,generation=1)["ok"]
        assert self.call("allow",job=self.caller.job,item="r18",generation=2)["ok"]
        original=service.Worker.step
        def step(worker,name,state,note=""):
            original(worker,name,state,note)
            if name=="archive" and state=="not sent" and self.when=="refused_then_foreign":
                raise LostReply()
        try:
            with patch.object(service.Worker,"step",step):
                self.worker()
        except (LostReply,TimeoutError):
            if self.when.endswith("_foreign"):
                self.receipt="another"
        attempts=[self.snap()]
        for _ in range(2):
            self.svc=Manual(self.svc.db)
            self.call("resume",job=self.caller.job)
            self.worker()
            attempts.append(self.snap())
        return attempts


def run(name):
    with tempfile.TemporaryDirectory(dir=HERE) as temp,contextlib.ExitStack() as ctx:
        f=Report(str(Path(temp)/"db"),name)
        for target,key,fn in ((adapters,"Site",lambda url:f),(adapters,"document",lambda path,base:f),
                              (service,"seen",lambda path:"fixture"),(service,"alive",lambda pid:pid>0)):
            ctx.enter_context(patch.object(target,key,fn))
        ctx.enter_context(patch.object(Planner,"final",side_effect=AssertionError("no model")))
        return f.execute()


if __name__=="__main__":
    sys.addaudithook(offline)
    cases=("clean","preexisting","no_precondition","before_then_foreign","refused_then_foreign","foreign",
           "after","wrong_shape","string","integer","read_timeout","late","unseen")
    print(json.dumps({k:run(k) for k in cases},indent=1))
