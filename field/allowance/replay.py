"""A delay before a second effect. All jobs and provider operations are inert."""
from contextlib import closing
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"listener"))
from legacy import run, Scenario, service, offline
from cancel import Manual


class Break(Exception):
    pass


class Pause(Scenario):
    def change(self,kind):
        with closing(service.record(self.svc.db)) as c:
            if kind=="missing":c.execute("delete from yes")
            elif kind=="binding":c.execute("update yes set content='other'")
            else:c.execute("update yes set until=0")

    def hook(self,stage):
        if stage=="before_archive":
            if self.when=="withdraw_waiting":
                self.withdraw()
            if self.when=="expire_early":self.change("expired")
        if stage=="before_save":
            if self.when in ("restart","expired_restart"):raise Break
            if self.when in ("expire_between","binding","missing"):self.change(self.when)

    def withdraw(self):
        assert self.call("take_back",job=self.job)["ok"]
        self.observed=self.call("status",job=self.job)["state"]

    def add(self,ref):
        self.adds+=1
        self.notes.append(ref)
        if self.when=="after_note":raise Break
        return ""

    def confirm_saved(self,ref):
        return self.notes==[ref]

    def prepare(self):
        self.adds=0
        self.observed=None
        self.job=self.caller.job=self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.worker()
        assert self.call("choose",job=self.job,generation=1,which=1)["ok"]
        assert self.call("allow",job=self.job,generation=2,item="r18")["ok"]

    def execute(self):
        self.prepare()
        if self.when=="withdraw_idle":self.withdraw()
        try:
            self.worker()
        except Break:
            if self.when!="restart":self.change("expired")
            self.when="continued"
            self.svc=Manual(self.svc.db)
            self.call("resume",job=self.job)
            self.worker()
        v=self.call("status",job=self.job)
        assert self.archives in ([],["r18"]) and self.notes in ([],["B"])
        return dict(archives=len(self.archives),adds=self.adds,notes=len(self.notes),
                    immediate=self.observed,final=v["state"],steps={k:r["state"] for k,r in v["steps"].items()})


CASES=("ordinary","withdraw_idle","withdraw_waiting","expire_early","expire_between","missing",
       "binding","restart","expired_restart","after_note")
if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({k:run(Pause,k) for k in CASES},indent=1))
