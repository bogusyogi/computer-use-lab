"""Use real worker result handling with inert note and report providers."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"outcome"))
from cancel import Scenario, adapters, service, Planner, offline


class Case(Scenario):
    def __init__(self,db,case):
        super().__init__(db,case,"")
        self.count=0
        self.reads=0

    def add(self,ref):
        self.count+=1
        if self.when in ("verified","file_only","late_reply","unclear_with_line"):
            self.notes.append(ref)
        if self.when=="file_only":
            raise adapters.PartialSave("the open editor is not verified")
        if self.when=="late_reply":
            raise TimeoutError("provider reply unavailable")
        return dict(verified="",empty=None,flag=False,zero=0,container={},
                    unknown="There may be a prompt.",
                    unclear_with_line="The operation did not return a receipt.")[self.when]

    def confirm_saved(self,ref):
        self.reads+=1
        return self.notes.count(ref)==1 and self.when!="file_only"

    def status(self):
        v=self.call("status",job=self.caller.job)
        return dict(state=v["state"],step=v["steps"]["save"]["state"],calls=self.count,
                    evidence=self.reads,lines=len(self.notes),
                    says=[x["text"] for x in v["speech"] if x["state"]=="playing"])

    def issue(self):
        self.caller.job=self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.worker()
        assert self.call("choose",job=self.caller.job,which=1,generation=1)["ok"]
        assert self.call("allow",job=self.caller.job,item="r18",generation=2)["ok"]

    def execute(self):
        self.issue()
        first="returned"
        try:
            self.worker()
        except TimeoutError:
            first="timeout escaped"
        start=self.status()
        self.call("resume",job=self.caller.job)
        self.worker()
        assert self.archives==["r18"]
        return dict(response=first,initial=start,after=self.status())


def run(cls,name):
    with tempfile.TemporaryDirectory(dir=HERE) as d,ExitStack() as ctx:
        f=cls(str(Path(d)/"ledger"),name)
        ctx.enter_context(patch.object(adapters,"Site",lambda url:f))
        ctx.enter_context(patch.object(adapters,"document",lambda path,base:f))
        ctx.enter_context(patch.object(service,"seen",lambda path:"fixture"))
        ctx.enter_context(patch.object(service,"alive",lambda pid:pid>0))
        ctx.enter_context(patch.object(Planner,"final",side_effect=AssertionError("no inference")))
        return f.execute()


if __name__=="__main__":
    sys.addaudithook(offline)
    cases=("verified","empty","flag","zero","container","unknown","unclear_with_line","file_only","late_reply")
    print(json.dumps({name:run(Case,name) for name in cases},indent=1))
