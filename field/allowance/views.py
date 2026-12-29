"""Record a combined mutation receipt and the later fresh view on inert service jobs."""
from contextlib import closing
import json
import sys
from replay import Pause, run, service, offline
from cancel import Manual
from report_status import project

class Trace(Pause):
    def view(self,name):
        v=self.call("view",job=self.job)
        status=self.call("status",job=self.job)
        assert v["goal"]==status["goal"]
        self.frames[name]=v
        return status

    def hook(self,stage):
        if stage=="sending_archive":
            self.view("archive_pending")
            if self.when=="cancel_early":
                self.frames["cancel"]=self.call("cancel",job=self.job,with_view=True)
        if stage=="before_save":
            self.view("archive_verified")
            if self.when=="expired":
                self.change("expired")

    def add(self,ref):
        self.view("note_pending")
        if self.when=="cancel_late":
            self.frames["cancel"]=self.call("cancel",job=self.job,with_view=True)
        self.notes.append(ref)
        return ""

    def execute(self):
        self.frames={}
        a=self.call("begin",goal=dict(site="private-url",document="private-doc",report="private-report"),with_view=True)
        self.frames["initial"]=a
        self.caller.job=self.job=a["next_view"]["job"]
        self.worker()
        self.view("unselected")
        self.frames["first"]=self.call("choose",job=self.job,which=0,with_view=True)
        self.frames["selected"]=self.call("choose",job=self.job,which=1,with_view=True)
        self.frames["old_choice"]=self.call("allow",job=self.job,generation=2,item="r17",with_view=True)
        auth=dict(request="private-request",call="allow",job=self.job,generation=3,item="r18",with_view=True)
        self.frames["authorized"]=self.svc.call(auth)
        self.worker()
        if self.when=="expired":
            status=self.view("review")
            assert "fresh approval" in project(self.job,status)["answer"]
            self.when="renewed"
            self.svc=Manual(self.svc.db)
            offer=self.svc.note_offer(self.job)
            assert self.svc.approve_note(offer,"renew")["ok"]
            self.view("note_only")
            self.worker()
        self.svc=Manual(self.svc.db)
        self.frames["duplicate"]=self.svc.call(auth)
        self.view("end")
        if self.when=="ordinary":
            with closing(service.record(self.svc.db)) as c:c.execute("delete from archive_proof")
            status=self.view("lost_proof")
            assert project(self.job,status) is None
        return self.frames


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({k:run(Trace,k) for k in ("ordinary","expired","cancel_early","cancel_late")},indent=1))
