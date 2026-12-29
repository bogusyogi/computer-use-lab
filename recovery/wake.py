"""Host-only experiment for one effect. Evidence is supplied by trusted host code, never by a caller."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"control"))
from wire import Approval, fingerprint
from budget import RequestBudget

NS=10**9


@dataclass(frozen=True)
class Target:
    machine:str
    principal:str
    account:str
    grant:str
    surface:str

    def encode(self):
        values=[self.machine,self.principal,self.account,self.grant,self.surface]
        if not all(type(x) is str and x.strip() for x in values):
            raise ValueError("incomplete target")
        return json.dumps(values,separators=(",",":"))


@dataclass(frozen=True)
class Observation:
    boot:str
    wall_ns:int
    elapsed_ns:int
    instance:str
    target:Target
    clock_verified:bool
    pending:bool


@dataclass(frozen=True)
class Receipt:
    operation:str
    binding:bytes


def valid(sample):
    return (type(sample) is Observation and type(sample.target) is Target
            and all(type(s) is str and s.strip() for s in (sample.boot,sample.instance))
            and all(type(n) is int and 0<=n<2**63 for n in (sample.wall_ns,sample.elapsed_ns))
            and sample.clock_verified is True and sample.pending is False)


class Host:
    """Trusted, in-process broker. A worker gets an outcome, never a permission to deliver."""
    def __init__(self,path,task,observe,receiver):
        self.approval=Approval(path,task)
        self.budget=RequestBudget(path,task)
        self.task=task
        self.observe=observe
        self.receiver=receiver

    @contextmanager
    def write(self):
        with closing(self.approval.connect()) as db:
            db.row_factory=sqlite3.Row
            db.execute("begin immediate")
            yield db
            db.commit()

    def enroll(self,scope,url,body):
        """Adopt an unused decision and its existing budget once. Never mint a replacement."""
        with self.write() as db:
            q=self.observe()
            if (not valid(q) or scope["actor"]!=q.target.principal or scope["account"]!=q.target.account):
                raise ValueError("unverified scope")
            target=q.target.encode()
            key=fingerprint(scope,url,body)
            row=db.execute("select * from decisions where id=? and state='given' and binding=?",
                           (self.task,key)).fetchone()
            if (not row or row["expiry"]*NS<=q.wall_ns or
                    not db.execute("select 1 from budgets where task=?",(self.task,)).fetchone()):
                raise ValueError("missing budget or live approval")
            db.execute("""create table if not exists wake(id text primary key, target text not null,
                boot text not null, base_wall integer, base_elapsed integer, wall integer, elapsed integer,
                epoch integer not null, instance text, active integer not null, stopped integer not null)""")
            db.execute("create table if not exists wake_history(id text, instance text, primary key(id,instance))")
            db.execute("create table if not exists wake_calls(id text, request text, primary key(id,request))")
            db.execute("insert into wake values(?,?,?,?,?,?,?,1,?,1,0)",
                       (self.task,target,q.boot,q.wall_ns,q.elapsed_ns,q.wall_ns,q.elapsed_ns,q.instance))
            db.execute("insert into wake_history values(?,?)",(self.task,q.instance))
            db.execute("update decisions set state='bound' where id=?",(self.task,))
            return 1

    def _row(self,db):
        return db.execute("""select w.*,d.binding,d.state,d.expiry from wake w
            join decisions d on d.id=w.id where w.id=?""",(self.task,)).fetchone()

    def _check(self,db,epoch,activating=False):
        row=self._row(db)
        if (not row or type(epoch) is not int or epoch!=row["epoch"] or row["stopped"]
                or row["state"]!="bound" or (not activating and not row["active"])):
            return None
        try:
            q=self.observe()
            ok=(valid(q) and q.boot==row["boot"] and q.instance==row["instance"]
                and q.target.encode()==row["target"] and q.wall_ns>=row["wall"]
                and q.elapsed_ns>=row["elapsed"] and q.wall_ns<row["expiry"]*NS
                and row["base_wall"]+q.elapsed_ns-row["base_elapsed"]<row["expiry"]*NS)
        except Exception:
            # Unknown observation failure revokes readiness for this lease.
            ok=False
        if not ok:
            db.execute("update wake set active=0 where id=?",(self.task,))
            return None
        db.execute("update wake set active=1,wall=?,elapsed=? where id=?",
                   (q.wall_ns,q.elapsed_ns,self.task))
        return q

    def wake(self,old_epoch,instance):
        """Host begins a transfer. Retire the old owner even if the replacement cannot be verified."""
        with self.write() as db:
            row=self._row(db)
            if not row or type(old_epoch) is not int or row["epoch"]!=old_epoch or row["stopped"]:
                return None
            db.execute("update wake set active=0 where id=?",(self.task,))
            if type(instance) is not str or not instance.strip() or row["state"]!="bound":
                return None
            if db.execute("select 1 from wake_history where id=? and instance=?",(self.task,instance)).fetchone():
                return None
            new=old_epoch+1
            db.execute("update wake set epoch=?,instance=? where id=?",(new,instance,self.task))
            db.execute("insert into wake_history values(?,?)",(self.task,instance))
        # Commit the fence before looking at the replacement. A failed wake cannot restore the old lease.
        with self.write() as db:
            return new if self._check(db,new,True) else None

    def status(self):
        with self.write() as db:
            row=self._row(db)
            if not row:return None
            funds=db.execute("select remaining from budgets where task=?",(self.task,)).fetchone()
            return dict(epoch=row["epoch"],state=row["state"],stopped=bool(row["stopped"]),
                        active=bool(row["active"] and not row["stopped"] and row["state"]=="bound"),
                        remaining=funds[0] if funds else None)

    def stop(self):
        with self.write() as db:
            db.execute("update wake set stopped=1,active=0 where id=?",(self.task,))
            db.execute("update decisions set state='revoked' where id=? and state='bound'",(self.task,))
            db.execute("update budgets set remaining=0 where task=?",(self.task,))

    def record_request(self,epoch,request):
        """Bookkeeping only. A repeated identity never reserves a second slot."""
        with self.write() as db:
            if type(request) is not str or not request.strip() or not self._check(db,epoch):
                return "held"
            if db.execute("select 1 from wake_calls where id=? and request=?",(self.task,request)).fetchone():
                return "already counted"
            if not self.budget._reserve(db):return "held"
            db.execute("insert into wake_calls values(?,?)",(self.task,request))
            return "counted"

    def submit(self,epoch,scope,url,body):
        """Only the synthetic receiver runs here. No network operation, no guest-side dispatch."""
        key=fingerprint(scope,url,body)
        with self.write() as db:
            q=self._check(db,epoch)
            if not q or not self.approval._consume(db,key,"bound",q.wall_ns/NS):
                return "held"
        try:
            self.receiver.submit(self.task,key)
        except OSError:
            return "unknown"
        return self.reconcile()

    def reconcile(self):
        """A receipt may confirm an earlier effect even after Stop. Never invoke submit here."""
        with self.write() as db:
            row=self._row(db)
            if not row:return "held"
            if row["state"]!="unknown":return row["state"]
            key=row["binding"]
        try:
            r=self.receiver.read(self.task)
        except OSError:
            return "unknown"
        if type(r) is Receipt and r.operation==self.task and type(r.binding) is bytes and r.binding==key:
            self.approval.transition("unknown","accepted")
        return self.approval.status()
