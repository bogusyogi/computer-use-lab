"""A cooperating memo application represented by disposable SQLite tables only."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import json
import sqlite3


@dataclass(frozen=True)
class Intent:
    job: str = "report-4"
    operation: str = "note-once"
    account: str = "work"
    document: str = "notes-8"
    revision: int = 7
    reference: str = "B"
    history: int = 1
    until: int = 20


@dataclass(frozen=True)
class Observation:
    result: str
    visible: bool | None = None
    confirmed: bool = False
    appended: bool = False


def encoded(intent):
    return json.dumps(asdict(intent),sort_keys=True,allow_nan=False)


def connect(path=":memory:"):
    db=sqlite3.connect(path,isolation_level=None,timeout=10)
    db.row_factory=sqlite3.Row
    return db


def initialize(db, intent):
    db.executescript("""
        create table effect(operation text primary key, intention text not null,
                            revision int not null);
        create table ledger(grant_body text not null, account text, document text,
                            revision int, owner int, cancelled int, permission int,
                            available int, history int, clock int);
        create table content(line text);
        create table events(delivery text, reference text);
    """)
    db.execute("insert into ledger values(?,?,?,?,1,0,1,1,?,10)",
               (encoded(intent),intent.account,intent.document,intent.revision,intent.history))


@contextmanager
def transaction(db):
    db.execute("begin immediate")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


class Rollback(Exception):
    pass


def dispatch(db, arm, proposal, owner, delivery, interrupt=False):
    """One provider-owned transaction. No case name or injected truth is visible."""
    if arm not in ("presence", "readonly", "conditional"):
        raise ValueError("unknown caller")
    key=encoded(proposal)
    with transaction(db):
        s=db.execute("select * from ledger").fetchone()
        if (s["owner"]!=owner or not s["available"] or not s["permission"]
            or key!=s["grant_body"] or s["account"]!=proposal.account
            or s["document"]!=proposal.document):
            return Observation("scope unavailable")
        count=db.execute("select count(*) from content where line=?",(proposal.reference,)).fetchone()[0]
        here=count==1
        if arm=="conditional":
            if s["history"]!=proposal.history:
                return Observation("receipt horizon unknown", here)
            existing=db.execute("select intention from effect where operation=?",
                                (proposal.operation,)).fetchone()
            if existing is not None:
                if existing[0]!=key:
                    return Observation("conflicting intention",here)
                return Observation("prior commit",here,True)
        if count:
            return Observation("current contents" if here else "duplicate contents",here)
        if arm=="readonly" or s["cancelled"] or s["clock"]>=proposal.until:
            return Observation("no new write",False)
        if arm=="conditional" and s["revision"]!=proposal.revision:
            return Observation("revision changed",False)
        db.execute("update ledger set revision=revision+1")
        db.execute("insert into content values(?)",(proposal.reference,))
        db.execute("insert into events values(?,?)",(delivery,proposal.reference))
        if interrupt:
            raise Rollback()
        if arm=="conditional":
            db.execute("insert into effect values(?,?,?)",
                       (proposal.operation,key,s["revision"]+1))
        return Observation("committed",True,True,True)
