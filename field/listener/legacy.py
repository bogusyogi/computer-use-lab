"""Pending recognition finals on the existing typed stream. No microphone, page or model."""
import contextlib
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"outcome"))
from cancel import Scenario, service, adapters, Planner, offline
from callers import Stream


class Replay(Scenario):
    def forward(self,operation,**args):
        answer=self.call(operation,**args)
        if self.cut and operation=="status":
            self.cut=False
            self.call("halt",final=False)
        return answer

    def execute(self):
        job=self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.caller.job=job
        self.worker()
        self.cut=False
        stream=Stream(self.forward,dict(site="fixture",document="notes"))
        stream.job=job
        assert stream.event(dict(kind="final",text="The first one."))["ok"]
        words="No, the other one." if self.when=="late_correction" else "Yes, archive the Sales one."
        stream.event(dict(kind="draft",text=words))
        if self.when in ("late_yes","late_correction"):
            stream.event(dict(kind="kws",word="ZEPHYR_STOP"))
        elif self.when=="external_stop":
            self.call("halt",final=False)
        elif self.when=="during_read":
            self.cut=True
        elif self.when=="cancel":
            stream.event(dict(kind="kws",word="ZEPHYR_CANCEL"))
        elif self.when=="interrupt":
            stream.event(dict(kind="interrupt"))
        answer=stream.event(dict(kind="final",text=words))
        state=self.call("status",job=job)
        assert not state["steps"] and not self.archives and not self.notes
        return dict(state=state["state"],generation=state["generation"],pick=state["pick"],
                    accepted=answer.get("ok",False),ask=bool(answer.get("ask")))


def run(cls,case):
    with tempfile.TemporaryDirectory(dir=HERE) as d,contextlib.ExitStack() as ctx:
        f=cls(str(Path(d)/"ledger"),case,"")
        for target,attr,fn in ((adapters,"Site",lambda url:f),(adapters,"document",lambda path,base:f),
                              (service,"seen",lambda path:"fixture"),(service,"alive",lambda pid:pid>0)):
            ctx.enter_context(patch.object(target,attr,fn))
        ctx.enter_context(patch.object(Planner,"final",side_effect=AssertionError("no live inference")))
        return f.execute()


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({k:run(Replay,k) for k in ("plain","interrupt","late_yes","late_correction",
                                             "external_stop","during_read","cancel")},indent=1))
