"""One-step page corrections in the lab. All queue operations require a write transaction."""
import hashlib
import json
import re
from urllib.parse import urlsplit
from uuid import uuid4

class Hold(ValueError):
    """A failed precondition before this step was attempted."""


WINDOW_NS = 30_000_000_000
TABLE = """create table if not exists page_context(
    id integer primary key, parent integer, source integer, host text not null,
    epoch integer not null, opened integer not null, ticket text);"""


def digest(value):
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def http(url):
    if type(url) is not str or not url or any(ord(c)<=32 for c in url):
        return False
    try:
        p=urlsplit(url)
        return p.scheme in ("http","https") and bool(p.hostname) and p.username is None
    except ValueError:
        return False


def history(history,index):
    """Return the current history entry and its URL digest. Never store the search text here."""
    entries=history["entries"]
    if type(index) is not int or not 0<=index<len(entries):
        raise ValueError("missing history entry")
    e=entries[index]
    if type(e["id"]) is not int or not http(e["url"]):
        raise ValueError("unsupported history entry")
    return e["id"],digest(e["url"])


def receipt(target,before,after,options,picked,at):
    """A correction requires a distinct pair and a known round trip."""
    if (not isinstance(options,list) or len(options)!=2
            or not all(isinstance(o,list) and len(o)==7 and type(o[1]) is str
                       and (o[2] is None or type(o[2]) is str)
                       and o[3] in ("","_self") and o[4] is False and o[5]!="true"
                       and type(o[6]) is str for o in options)
            or type(picked) is not int or picked not in (1,2)
            or not all(http(o[0]) for o in options) or options[0][0]==options[1][0]
            or not all(o[1] or o[2] for o in options) or options[picked-1][0]!=at):
        return None
    try:
        i=before["currentIndex"]
        j=after["currentIndex"]
        origin,prev=history(before,i)
        landed,nxt=history(after,j)
        if j!=i+1 or history(after,i)!=(origin,prev) or nxt!=digest(at):
            return None
        if origin==landed or prev==nxt:
            return None
        return dict(version=1,target=target,origin=origin,landed=landed,
                    before=prev,after=nxt,options=digest(options))
    except (TypeError,ValueError,KeyError,IndexError):
        return None


def valid(note):
    if not isinstance(note,dict) or type(note.get("of")) is not int or note["of"]!=2:
        return False
    if (type(note.get("picked")) is not int or note["picked"] not in (1,2)
            or not http(note.get("at"))):
        return False
    proof=note.get("route")
    if not isinstance(proof,dict):
        return False
    return (type(proof.get("version")) is int and proof["version"]==1
            and type(proof.get("target")) is str and bool(proof["target"])
            and all(type(proof.get(k)) is int for k in ("origin","landed"))
            and proof["origin"]!=proof["landed"]
            and all(type(proof.get(k)) is str and re.fullmatch("[0-9a-f]{64}",proof[k]) for k in ("before","after","options"))
            and proof["before"]!=proof["after"] and proof["after"]==digest(note["at"]))


def check(route,target,view,options=None):
    """Verify the landing before Back, then the original page and both candidates before Click."""
    if target!=route["target"]:
        raise Hold("the result tab changed")
    i=view["currentIndex"]
    origin=(route["origin"],route["before"])
    if options is None:
        if history(view,i)!=(route["landed"],route["after"]) or history(view,i-1)!=origin:
            raise Hold("the history changed")
    elif history(view,i)!=origin or digest(options)!=route["options"]:
        raise Hold("the result list changed")


def enqueue(c,steps,runtime,epoch,now,source=None):
    if not c.in_transaction:raise RuntimeError("queue transaction required")
    parent=c.execute("select max(id) from doing").fetchone()[0]
    if steps[0][0] in ("go","new_tab") or (steps[0][0]=="open_browser" and
                                           (len(steps)==1 or steps[1][0]=="go")):
        parent=None
    ids=[]
    for step in steps:
        ticket=uuid4().hex if step[0]=="click" else None
        i=c.execute("insert into doing(step,state) values(?,'waiting')",(json.dumps(step),)).lastrowid
        c.execute("insert into page_context values(?,?,?,?,?,?,?)",
                  (i,parent,source,runtime,epoch,now,ticket))
        ids.append(i)
        parent=i
    answer=dict(ok=True,ids=ids)
    if ticket:answer["selection"]=dict(id=ids[-1],ticket=ticket)
    return answer


def recent(row,runtime,epoch,now):
    return (row["host"]==runtime and row["epoch"]==epoch and row["opened"]<=now<row["opened"]+WINDOW_NS)


def selected(c,row_id,runtime,epoch,now):
    row=c.execute("""select d.*,p.ticket,p.epoch,p.host,p.opened from doing d
                     join page_context p using(id) where d.id=?""",(row_id,)).fetchone()
    if not row or row["state"]!="done" or not recent(row,runtime,epoch,now):
        raise ValueError("no current selection")
    try:
        step=json.loads(row["step"])
        note=json.loads(row["note"])
    except (ValueError,TypeError):
        raise ValueError("missing selection evidence") from None
    if (not valid(note) or not isinstance(step,list) or len(step)!=2 or step[0]!="click"
            or type(step[1]) is not int or (2 if step[1]==-1 else step[1])!=note["picked"]):
        raise ValueError("two verified results are needed")
    return row,note


def prior(c,selection,runtime,epoch,now):
    if not c.in_transaction:raise RuntimeError("queue transaction required")
    if not isinstance(selection,dict) or type(selection.get("id")) is not int or type(selection.get("ticket")) is not str:
        raise ValueError("which pair of results?")
    last=c.execute("select max(id) from doing").fetchone()[0]
    if last!=selection["id"] or c.execute("select 1 from doing where state in ('waiting','running')").fetchone():
        raise ValueError("the selection is no longer the last step")
    row,note=selected(c,last,runtime,epoch,now)
    if not row["ticket"] or selection["ticket"]!=row["ticket"]:
        raise ValueError("that selection belongs to a different request")
    return row,note


def correction_basis(c,selection,runtime,epoch,now):
    try:
        row,_=prior(c,selection,runtime,epoch,now)
    except ValueError:
        return None
    return digest(["result-pair-v1",runtime,epoch,row["id"],row["ticket"],
                   row["opened"],row["step"],row["note"]])


def correct(c,selection,runtime,epoch,now):
    row,note=prior(c,selection,runtime,epoch,now)
    return enqueue(c,[["back"],["click",3-note["picked"]]],runtime,epoch,now,row["id"])


def take(c,runtime,epoch,now):
    """Take one eligible step. Preserve unrelated named navigation after a failed chain."""
    if not c.in_transaction:raise RuntimeError("queue transaction required")
    while True:
        x=c.execute("""select d.*,p.parent,p.source,p.host,p.epoch,p.opened from doing d
                       left join page_context p using(id) where d.state='waiting' order by d.id limit 1""").fetchone()
        if not x:return None
        route=None
        try:
            if not x["host"]:
                raise ValueError("legacy queue entry lacks context")
            if x["parent"] is not None and not c.execute(
                    "select 1 from doing where id=? and state='done'",(x["parent"],)).fetchone():
                raise ValueError("a required earlier step was not verified")
            if x["source"] is not None:
                _,note=selected(c,x["source"],runtime,epoch,now)
                route=note["route"]
                step=json.loads(x["step"])
                if step not in (["back"],["click",3-note["picked"]]):
                    raise ValueError("wrong correction step")
        except ValueError as e:
            c.execute("update doing set state='dropped',note=? where id=?",(str(e),x["id"]))
            continue
        c.execute("update doing set state='running' where id=?",(x["id"],))
        return x,route


def supported(steps):
    if not isinstance(steps,list) or not 1<=len(steps)<=64:
        return False
    for s in steps:
        if not isinstance(s,list) or not s or type(s[0]) is not str:
            return False
        if s[0] in ("open_browser","back","forward","reload","new_tab"):
            if len(s)!=1:return False
        elif s[0] in ("go","search"):
            if len(s)!=2 or type(s[1]) is not str or not s[1].strip():return False
        elif s[0]=="click":
            if len(s)!=2 or type(s[1]) is not int or not (s[1]>0 or s[1]==-1):return False
        elif s[0]=="scroll":
            if len(s)!=2 or s[1] not in ("up","down"):return False
        else:
            return False
    return True
