"""Host-side report and page correction turns. Only the trusted local listener issues an onset."""
import json
from contextlib import closing
from threading import RLock
from uuid import uuid4
from question import stamp
from navigation import correction_basis

MUTATIONS=frozenset(("choose","allow","take_back","cancel","hush"))
MAX_NS=30_000_000_000


def _input(c):
    return c.execute("select * from voice_input where one=1").fetchone()


def _question(c,job,epoch):
    j=c.execute("select * from jobs where id=?",(job,)).fetchone()
    if not j:
        return None
    return stamp(job,j["generation"],j["state"],j["pick"],json.loads(j["choices"] or "[]"),epoch)


def basis(c,job,epoch,selection,host,now):
    if job is None:
        return correction_basis(c,selection,host,epoch,now)
    return _question(c,job,epoch)


def current(c,row,now,selection=None):
    return (row["opened"]<=now<row["expires"] and row["basis"]
            and row["basis"]==basis(c,row["job"],row["stop_epoch"],selection,row["host"],now))


def consume(c,runtime,request,now):
    """Called inside the same write transaction as the mutation and its request receipt."""
    if not c.in_transaction:
        raise RuntimeError("a turn requires a transaction")
    row=_input(c)
    tag=request["turn"]
    if (type(tag) is not str or not tag or tag!=row["turn"] or runtime!=row["host"]):
        return False
    c.execute("update voice_input set turn=null where one=1")
    if request.get("final") is not True:
        return False
    if row["job"] is None:
        return (request.get("call")=="other" and "job" not in request
                and current(c,row,now,request.get("selection")))
    return (request.get("call") in MUTATIONS and request.get("job")==row["job"]
            and current(c,row,now))


class _Channel:
    """One owner on the host. Failure to validate a replacement keeps the prior binding."""
    def __init__(self,svc,job,selection):
        from service import record, Tx
        self.svc=svc
        self.job=job
        self.selection=selection
        self.owner=uuid4().hex
        self.lock=RLock()
        self.active=None
        with closing(record(svc.db)) as c,Tx(c):
            if not basis(c,job,_input(c)["stop_epoch"],selection,svc.runtime,svc.turn_time()):
                raise ValueError("no current question or pair")
            c.execute("update voice_input set host=?,owner=?,job=?,turn=null where one=1",
                      (svc.runtime,self.owner,job))

    def onset(self,lifetime_ns=MAX_NS):
        """An authenticated front end calls this before decoding. The model cannot issue it."""
        from service import record, Tx
        if type(lifetime_ns) is not int or not 0<lifetime_ns<=MAX_NS:
            raise ValueError("invalid listening interval")
        with closing(record(self.svc.db)) as c,Tx(c):
            slot=_input(c)
            if (slot["host"],slot["owner"],slot["job"])!=(self.svc.runtime,self.owner,self.job):
                return None
            now=self.svc.turn_time()
            bound=basis(c,self.job,slot["stop_epoch"],self.selection,self.svc.runtime,now)
            if not bound:
                return None
            tag=uuid4().hex
            c.execute("update voice_input set turn=?,opened=?,expires=?,basis=? where one=1",
                      (tag,now,now+lifetime_ns,bound))
            return tag

    def abandon(self,tag):
        from service import record, Tx
        with closing(record(self.svc.db)) as c,Tx(c):
            c.execute("update voice_input set turn=null where host=? and owner=? and turn=?",
                      (self.svc.runtime,self.owner,tag))

    def final(self,tag,words):
        """Only one final proposal is allowed. A clarification also ends the turn."""
        if type(tag) is not str or not tag:
            return dict(ok=False,why="missing turn")
        with self.lock:
            from service import record, Tx
            with closing(record(self.svc.db)) as c,Tx(c):
                slot=_input(c)
                if (slot["host"],slot["owner"],slot["turn"])!=(self.svc.runtime,self.owner,tag):
                    return dict(ok=False,why="obsolete turn")
                if not current(c,slot,self.svc.turn_time(),self.selection):
                    c.execute("update voice_input set turn=null where one=1")
                    return dict(ok=False,why="expired or changed turn")
            self.active=tag
            try:
                if type(words) is not str or len(words)>512:
                    return dict(ok=False,why="invalid final")
                return self.interpret(words)
            finally:
                self.active=None
                self.abandon(tag)


class Listener(_Channel):
    """One report only. A replacement host must attach anew."""
    def __init__(self,svc,job):
        from callers import ReportVoice
        if type(job) is not str or not job:
            raise ValueError("missing report")
        super().__init__(svc,job,None)
        self.voice=ReportVoice(self.forward,dict(document="bound",site="bound"))
        self.voice.job=job

    def stop(self,tag):
        """Explicit host interrupt for the bound report. No transcript can select a new job."""
        if type(tag) is not str or not tag:
            return dict(ok=False,why="missing report turn")
        return self.svc._call(dict(call='stop_report',request='report-stop-'+self.owner+'-'+tag,
                                   onset=tag,owner=self.owner,job=self.job),local=True)

    def forward(self,call,**fields):
        if call=="status" and fields.get("job")==self.job:
            return self.svc.call(dict(call=call,job=self.job))
        if call not in MUTATIONS or fields.get("job")!=self.job or not self.active:
            return dict(ok=False,ask="Which report job do you mean?")
        self.submitted=True
        return self.svc.call(dict(fields,call=call,turn=self.active,final=True,request="turn-"+self.active))

    def interpret(self,words):
        from callers import clean
        from report_status import project
        from service import record, Tx
        op,_=self.voice.understand(clean(words))
        if op=="begin":
            return dict(ok=False,ask="Please start a separate conversation for another job.")
        self.submitted=False
        reply=self.voice.final(words)
        if not reply.get("ok") or "steps" not in reply:
            return reply
        if not self.submitted:
            # Confirm the reader still owns this turn at the release of the status answer.
            with closing(record(self.svc.db)) as c,Tx(c):
                slot=_input(c)
                if ((slot["host"],slot["owner"],slot["turn"])!=(self.svc.runtime,self.owner,self.active)
                        or not current(c,slot,self.svc.turn_time())):
                    return dict(ok=False,why="status turn changed")
                reply=dict(ok=True,**self.svc.report(c,self.job))
                c.execute("update voice_input set turn=null where one=1")
        return project(self.job,reply) or dict(ok=False,why="cannot verify report status")


class PageCorrection(_Channel):
    """One pair identified by the host. Cannot start new browsing or change a report."""
    def __init__(self,svc,selection):
        if type(selection) is not dict:
            raise ValueError("missing page selection")
        super().__init__(svc,None,dict(selection))

    def interpret(self,words):
        from callers import Stream
        client=Stream(self.forward,dict(document="bound",site="bound"))
        client.selection=self.selection
        reply=client.sentence(words)
        return reply or dict(ok=False,ask="Which result do you mean?")

    def forward(self,call,**fields):
        if call!="other" or fields.get("selection")!=self.selection or not self.active:
            return dict(ok=False,ask="This turn can only correct the selected result.")
        return self.svc.call(dict(call="other",selection=self.selection,
                                  turn=self.active,final=True,request="turn-"+self.active))
