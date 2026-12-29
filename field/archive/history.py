"""A new note must not inherit uncorrelated or changed evidence."""
import json
import sys
from unittest.mock import patch
from claims import Report, LostReply, Manual, service, adapters, offline, HERE, contextlib, tempfile, Path


class Paused(Report):
    def hook(self,stage):
        if stage=="before_save" and self.when!="resumed":
            raise LostReply()

    def execute(self):
        self.caller.job=self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.worker()
        assert self.call("choose",job=self.caller.job,which=1,generation=1)["ok"]
        assert self.call("allow",job=self.caller.job,item="r18",generation=2)["ok"]
        try:
            self.worker()
        except LostReply:
            pass
        else:
            raise AssertionError("pause missing")
        previous=self.snap()
        assert previous["archive"]=="proven" and previous["notes"]==0
        self.svc=Manual(self.svc.db)
        db=service.record(self.svc.db)
        try:
            if db.execute("select 1 from sqlite_master where name='archive_proof'").fetchone():
                if self.when=="legacy":
                    db.execute("delete from archive_proof")
                if self.when=="mismatch":
                    db.execute("update archive_proof set operation='different operation'")
        finally:
            db.close()
        self.when="resumed"
        self.call("resume",job=self.caller.job)
        self.worker()
        return self.snap()


def trial(case):
    with tempfile.TemporaryDirectory(dir=HERE) as tmp,contextlib.ExitStack() as ctx:
        f=Paused(str(Path(tmp)/"ledger"),case)
        for target,key,fn in ((adapters,"Site",lambda url:f),(adapters,"document",lambda path,base:f),
                              (service,"seen",lambda path:"fixture"),(service,"alive",lambda pid:pid>0)):
            ctx.enter_context(patch.object(target,key,fn))
        return f.execute()


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({k:trial(k) for k in ("same","legacy","mismatch")},indent=1))
