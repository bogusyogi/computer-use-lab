"""Reopen the lab ledger. Only the service and SQLite are real."""
import contextlib
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "outcome"))
from cancel import Scenario, Manual, adapters, service, Planner, offline


class Interrupted(Exception):
    pass


class Ledger(Scenario):
    """A memo provider with a separable query and a count of actual insertions."""
    def __init__(self, db, case):
        super().__init__(db, case, "")
        self.adds = self.inserts = self.queries = 0
        self.first = True
        self.verified = False
        self.receipts = []
        if case == "unsupported":
            self.confirm_saved = None

    def hook(self, stage):
        if self.first and stage == "after_save" and self.when != "durable_proof":
            raise Interrupted()

    def add(self, ref):
        self.adds += 1
        if self.first and self.when in ("before", "late_proof"):
            raise Interrupted()
        if ref not in self.notes or self.when == "plain_append":
            self.notes.append(ref)
            self.inserts += 1
        return ""

    def confirm_saved(self, ref):
        self.queries += 1
        if self.when == "unreadable":
            raise OSError("fixture unavailable")
        if self.when == "bad_reply":
            return "yes"
        if self.when == "cancel_check":
            self.call("cancel", job=self.caller.job)
        return self.when != "replaced" and self.notes.count(ref) == 1

    def data(self):
        state = self.call("status", job=self.caller.job)
        return dict(state=state["state"], archive=state["steps"]["archive"]["state"],
                    save=state["steps"]["save"]["state"], visible=len(self.notes),
                    calls=self.adds, inserts=self.inserts, queries=self.queries,
                    narrating=[x["text"] for x in state["speech"] if x["state"]=="playing"])

    def run(self):
        job = self.call("begin",goal=dict(site="fixture",document="notes",report="report"))["job"]
        self.caller.job = job
        self.worker()
        assert self.call("choose",job=job,generation=1,which=1)["ok"]
        assert self.call("allow",job=job,generation=2,item="r18")["ok"]

        def point_at_proof(original):
            def step(worker, name, state, note=""):
                original(worker, name, state, note)
                if self.when == "durable_proof" and name == "save" and state == "proven":
                    raise Interrupted()
            return step

        try:
            with patch.object(service.Worker, "step", point_at_proof(service.Worker.step)):
                self.worker()
        except Interrupted:
            pass
        else:
            raise AssertionError("no interruption")
        self.first = False
        before = self.data()
        if self.when in ("removed", "durable_proof"):
            self.notes.clear()  # deliberate subsequent user edit
        if self.when == "two_lines":
            self.notes.append("B")
        if self.when == "cancel":
            self.call("cancel", job=job)
        recovery = []
        for repeat in range(2):
            if repeat == 1 and self.when == "late_proof" and not self.notes:
                self.notes.append("B")  # a response becomes visible later, outside this process
            self.svc = Manual(self.svc.db)
            reply = self.call("resume",job=job)
            assert reply["ok"]
            self.worker()
            recovery.append(self.data())
        assert self.archives == ["r18"]
        return dict(before=before, resumes=recovery)


CASES = ("retained", "removed", "plain_append", "before", "late_proof", "durable_proof",
         "replaced", "two_lines", "unreadable", "bad_reply", "unsupported", "cancel", "cancel_check")


def run(case):
    with tempfile.TemporaryDirectory(dir=HERE) as folder, contextlib.ExitStack() as ctx:
        f = Ledger(str(Path(folder) / "ledger"),case)
        for owner, name, function in [
            (adapters, "Site", lambda url:f), (adapters,"document",lambda path,base:f),
            (service,"seen",lambda p:"fixture"), (service,"alive",lambda p:p>0)]:
            ctx.enter_context(patch.object(owner,name,function))
        ctx.enter_context(patch.object(Planner,"final",side_effect=AssertionError("live planner")))
        return f.run()


if __name__ == "__main__":
    sys.addaudithook(offline)
    print(json.dumps({case:run(case) for case in CASES}, indent=1))
