"""Exercise actual request/choice transactions. No permitted scheduling or model calls."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"outcome"))
from cancel import Scenario, adapters, service, Planner, offline
from callers import Voice, Stream

CASES=("local_other","local_yes","handoff_other","handoff_yes","handoff_then_yes",
       "job_alone","old_job","older_generation","same_pick_after_edits","old_yes",
       "handoff_obsolete","job_during_read","pick_during_read","yes_during_read",
       "answer_twice","ambiguous_team","question_yes","question_cancel")


class Schedule(Scenario):
    def prepare(self):
        job=self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.caller.job=job
        self.worker()
        answered=self.call("choose",job=job,generation=1,which=0)
        assert answered["item"]["id"]=="r17"
        return job,dict(answered,job=job)

    def forward(self,op,**args):
        r=self.call(op,**args)
        if op!="status":
            self.trace.append([op,"A" if args.get("job")==self.a else "B",r["ok"]])
        if op=="status" and self.barrier:
            self.barrier=False
            if self.when=="job_during_read":
                self.agent.job=self.b
            elif self.when=="pick_during_read":
                self.replace()
            elif self.when=="yes_during_read":
                self.accept()
        return r

    def replace(self,gen=2):
        assert self.call("choose",job=self.a,generation=gen,which="other")["ok"]

    def accept(self):
        assert self.call("allow",job=self.a,generation=2,item="r17")["ok"]

    def finish(self,words):
        if type(self.agent)==Stream:
            return self.agent.sentence(words)
        return self.agent.final(words)

    def run(self,cls):
        self.trace=[]
        self.barrier=False
        self.a,self.prompt=self.prepare()
        self.b,_=self.prepare()
        self.agent=v=cls(self.forward,dict(site="fixture",document="notes"))
        v.job=self.a
        if self.when.startswith("handoff"):
            if hasattr(v,"inherit_choice"):
                v.inherit_choice(self.prompt)
        elif self.when!="job_alone":
            v.asked=self.prompt
        if self.when in ("old_job","old_yes"):
            v.job=self.b
        if self.when in ("older_generation","handoff_obsolete","same_pick_after_edits"):
            self.replace()
            if self.when=="same_pick_after_edits":
                self.replace(3)
        if self.when=="answer_twice":
            self.accept()
        words=dict(local_yes="Yes.",handoff_yes="Yes.",old_yes="Yes.",answer_twice="Yes.",
                   ambiguous_team="The Legal team.",question_yes="Yes?",question_cancel="Cancel?")
        self.barrier=True
        r=self.finish(words.get(self.when,"No, the other one."))
        if self.when=="handoff_then_yes" and r.get("ok") and r.get("item"):
            r=self.finish("Yes, archive the Finance one.")
        def outcome(job):
            s=self.call("status",job=job)
            assert not s["steps"]
            return [s["generation"],s["state"],s["pick"]]
        assert not self.archives and not self.notes
        return dict(a=outcome(self.a),b=outcome(self.b),trace=self.trace,
                    response="ask" if r.get("ask") else "refused" if not r.get("ok")
                    else "status" if "state" in r else "ack")


def run(name,cls):
    with tempfile.TemporaryDirectory(dir=HERE) as d,ExitStack() as ctx:
        f=Schedule(str(Path(d)/"record"),name,"")
        for target,attr,fn in [(adapters,"Site",lambda url:f),(adapters,"document",lambda path,base:f),
                               (service,"seen",lambda path:"fixture"),(service,"alive",lambda pid:pid>0)]:
            ctx.enter_context(patch.object(target,attr,fn))
        ctx.enter_context(patch.object(Planner,"final",side_effect=AssertionError("no live inference")))
        return f.run(cls)


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({cls.__name__:{case:run(case,cls) for case in CASES}
                      for cls in (Voice,Stream)},indent=1))
