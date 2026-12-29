"""A provider reports a pending save sheet. No dialog controls exist in this fixture."""
from dataclasses import replace
import json
import sys
from legacy import Case, run, offline
from report_status import project
from save_evidence import Signal, Evidence

CASES=("refused","open","cleared","wrong_file","changed_draft","empty_disk","empty_live",
       "duplicate_live","boolean_count","string_flag","other_job","other_reference",
       "old_reply","plain_yes","unavailable","cancel_after_sheet","lost_notice","lost_provider",
       "lost_then_clear","blank_identity","check_then_clear")


class ReplyLost(Exception):
    pass


class Sheet(Case):
    def add(self,ref):
        self.count+=1
        self.initial_query=None
        if self.when not in ("refused","empty_disk"):
            self.notes.append(ref)
        if self.when=="refused":
            return Signal.REFUSED
        if self.when.startswith("lost_"):
            raise ReplyLost()
        return Signal.PROMPT

    def confirm_saved(self,ref):
        self.ordinary+=1
        return self.notes.count(ref)==1

    def inspect_prompt(self,q):
        self.reads+=1
        if self.when=="unavailable":
            raise TimeoutError()
        if self.when=="plain_yes":
            return True
        if self.when=="old_reply":
            if self.initial_query is None:
                self.initial_query=q
                return None
            q=self.initial_query
        if self.when=="other_job":
            q=replace(q,job="another")
        if self.when=="other_reference":
            q=replace(q,reference="A")
        clear=(self.when not in ("open","lost_notice") and
               (self.when!="check_then_clear" or self.reads==2))
        return Evidence(query=q,same_document=self.when!="wrong_file",
                        prompt_cleared=clear if self.when!="string_flag" else "true",
                        draft_preserved=self.when!="changed_draft",disk_count=len(self.notes),
                        live_count={"empty_live":0,"duplicate_live":2,"boolean_count":True}.get(self.when,1))

    def execute(self):
        self.ordinary=0
        self.issue()
        if self.when=="blank_identity":
            from cancel import service
            db=service.record(self.svc.db)
            try:
                db.execute("update jobs set base='' where id=?",(self.caller.job,))
            finally:
                db.close()
        try:
            self.worker()
        except ReplyLost:
            if self.when=="lost_provider":
                self.inspect_prompt=None
        first=self.status()
        if self.when=="cancel_after_sheet":
            assert self.call("cancel",job=self.caller.job)["ok"]
        resumed=[]
        for i in range(2):
            self.call("resume",job=self.caller.job)
            self.worker()
            r=self.status()
            v=self.call("status",job=self.caller.job)
            readout=project(self.caller.job,v)
            assert readout and "archive was verified" in readout["answer"]
            r["answer"]=readout["answer"]
            resumed.append(r)
        assert self.archives==["r18"] and self.count==1
        return dict(first=first,resumed=resumed,ordinary=self.ordinary)


if __name__=="__main__":
    sys.addaudithook(offline)
    sample=("lost_notice","lost_provider","lost_then_clear") if "--lost" in sys.argv else CASES
    print(json.dumps({name:run(Sheet,name) for name in sample},indent=1))
