"""A second write requires an unexpired authorization, including after an interruption."""
import json
import math
import time
from uuid import uuid4
from archive_receipt import identifier
from dispatch import digest

TABLE="""create table if not exists note_review(job text primary key, generation integer not null,
         binding text not null, base text not null, challenge text not null, state text not null, until real);"""


def end(seconds):
    if type(seconds) not in (int,float) or seconds<=0:
        return None
    now=time.time()
    try:
        deadline=now+seconds
    except OverflowError:
        return None
    return deadline if math.isfinite(deadline) and deadline>now else None


def issued(c,job,key):
    return c.execute("""select * from yes where job=? and generation=?
                        and content=? and state='used'""",(job["id"],job["generation"],key)).fetchone()


def review(c,job,key):
    return c.execute("""select * from note_review where job=? and generation=?
                        and binding=? and base=?""",(job["id"],job["generation"],key,job["base"])).fetchone()


def check(c,job,item,document):
    """Call only at first save admission, in the same transaction as the step entry."""
    if not c.in_transaction:
        raise RuntimeError("a note requires a transaction")
    key=digest(job,item,document)
    original=issued(c,job,key)
    if not original:
        return "unverified"
    row=review(c,job,key)
    now=time.time()
    if row is None:
        if c.execute("select 1 from note_review where job=?",(job["id"],)).fetchone():
            return "unverified"
        if original["until"]>now:
            return "approved"
    elif row["state"]=="given":
        if row["until"]>now:
            c.execute("update note_review set state='used' where job=?",(job["id"],))
            return "approved"
    else:
        return "unverified"
    c.execute("""insert or replace into note_review values(?,?,?,?,?,'offered',NULL)""",
              (job["id"],job["generation"],key,job["base"],uuid4().hex))
    return "expired"


def offer(c,job):
    """Only for a locally presented challenge. Never infer a new grant from a receipt."""
    if not job or job["state"]!="stopped" or type(job["pick"]) is not int:
        return None
    items=json.loads(job["choices"] or "[]")
    if not 0<=job["pick"]<len(items):return None
    item=items[job["pick"]]
    doc=json.loads(job["goal"])["document"]
    key=digest(job,item,doc)
    row=review(c,job,key)
    if not row or row["state"]!="offered" or not issued(c,job,key):
        return None
    if not c.execute("""select 1 from archive_proof p join steps s on p.job=s.job
                        where p.job=? and p.operation=? and s.name='archive' and s.state='proven'
                        and not exists(select 1 from steps where job=p.job and name='save')""",
                     (job["id"],identifier(key))).fetchone():
        return None
    return dict(requirement="note",job=job["id"],generation=job["generation"],object=item["id"],
                destination=doc,payload=item["ref"],challenge=row["challenge"])


def approve(c,job,proposal,seconds):
    if not c.in_transaction:
        raise RuntimeError("a note decision requires a transaction")
    until=end(seconds)
    if (not until or type(proposal) is not dict or type(proposal.get("generation")) is not int
            or proposal!=offer(c,job)):
        return False
    c.execute("update note_review set state='given',until=? where job=?",(until,job["id"]))
    c.execute("update jobs set state='ready',why='',pid=0,epoch=epoch+1 where id=?",(job["id"],))
    return True
