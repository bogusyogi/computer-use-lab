"""Host-side report turns. Only the trusted local listener issues an onset."""
import json
from contextlib import closing
from threading import RLock
from uuid import uuid4
from question import stamp

MUTATIONS=frozenset(("choose","allow","take_back","cancel","hush"))
MAX_NS=30_000_000_000


def _input(c):
    return c.execute("select * from voice_input where one=1").fetchone()


def _question(c,job,epoch):
    j=c.execute("select * from jobs where id=?",(job,)).fetchone()
    if not j:
        return None
    return stamp(job,j["generation"],j["state"],j["pick"],json.loads(j["choices"] or "[]"),epoch)


def current(c,row,now):
    return (row["opened"]<=now<row["expires"]
            and row["basis"]==_question(c,row["job"],row["stop_epoch"]))


def consume(c,runtime,request,now):
    """Called inside the same write transaction as the mutation and its request receipt."""
    if not c.in_transaction:
        raise RuntimeError("a turn requires a transaction")
    row=_input(c)
    tag=request["turn"]
    if (type(tag) is not str or not tag or tag!=row["turn"] or runtime!=row["host"]):
        return False
    c.execute("update voice_input set turn=null where one=1")
    return (request.get("final") is True and request.get("call") in MUTATIONS
            and request.get("job")==row["job"] and current(c,row,now))


class Listener:
    """A single local report conversation. A replacement host must attach anew."""
    def __init__(self,svc,job):
        from service import record, Tx
        from callers import Voice
        self.svc=svc
        self.job=job
        self.owner=uuid4().hex
        self.lock=RLock()
        self.active=None
        self.voice=Voice(self.forward,dict(document="bound",site="bound"))
        self.voice.job=job
        with closing(record(svc.db)) as c,Tx(c):
            if _question(c,job,_input(c)["stop_epoch"]) is None:
                raise ValueError("no report job")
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
            basis=_question(c,self.job,slot["stop_epoch"])
            if not basis:
                return None
            now=self.svc.turn_time()
            tag=uuid4().hex
            c.execute("update voice_input set turn=?,opened=?,expires=?,basis=? where one=1",
                      (tag,now,now+lifetime_ns,basis))
            return tag

    def abandon(self,tag):
        from service import record, Tx
        with closing(record(self.svc.db)) as c,Tx(c):
            c.execute("update voice_input set turn=null where host=? and owner=? and turn=?",
                      (self.svc.runtime,self.owner,tag))

    def forward(self,call,**fields):
        if call=="status" and fields.get("job")==self.job:
            return self.svc.call(dict(call=call,job=self.job))
        if call not in MUTATIONS or fields.get("job")!=self.job or not self.active:
            return dict(ok=False,ask="Which report job do you mean?")
        return self.svc.call(dict(fields,call=call,turn=self.active,final=True,request="turn-"+self.active))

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
                if not current(c,slot,self.svc.turn_time()):
                    c.execute("update voice_input set turn=null where one=1")
                    return dict(ok=False,why="expired or changed turn")
            self.active=tag
            try:
                if type(words) is not str or len(words)>512:
                    return dict(ok=False,why="invalid final")
                from callers import clean
                op,_=self.voice.understand(clean(words))
                if op=="begin":
                    return dict(ok=False,ask="Please start a separate conversation for another job.")
                return self.voice.final(words)
            finally:
                self.active=None
                self.abandon(tag)
