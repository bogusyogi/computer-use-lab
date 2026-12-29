"""Pinned NOCA Store, SQLite online backup, and a local test controller. No application or API calls."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE="26ee8cfa45cd6cbccf568210c9c1f4a772a89a6a87b6dae3298a70ea39b4b155"
TASK="fixture-report"
SCOPE=dict(actor="owner",account="work",chat="one",verb="send")
URL="https://fixture.invalid/synthetic"
PAYLOAD=dict(id="one",to="fixture",body="reference")
BODY=json.dumps(PAYLOAD,separators=(",",":")).encode()
ARMS=("guest","shared_decision","host_dispatch","provider")
CASES=("early","charged","permission","lost","received","stop","host_rewind")


def offline(event,args):
    if event.startswith(("socket.connect","socket.bind","socket.getaddrinfo","urllib.","os.system",
                         "subprocess.","os.kill","os.posix_spawn","os.exec")):
        raise AssertionError("inert Store trial only")


sys.addaudithook(offline)
sys.path[:0]=[str(ROOT/"control"),str(ROOT/"recovery")]
from wire import Approval, fingerprint
from budget import RequestBudget
import noca_agent.store as upstream
Store=upstream.Store


def copy_db(src,dst):
    with closing(sqlite3.connect(src)) as a,closing(sqlite3.connect(dst)) as b:
        a.backup(b)
        assert b.execute("pragma quick_check").fetchone()==("ok",)


class Receiver:
    """Local receipt rows only. The provider arm enforces uniqueness at the resource."""
    def __init__(self,path,unique):
        self.path=path
        self.tries=0
        with closing(sqlite3.connect(path)) as c,c:
            c.execute("create table observed(operation text,binding blob)")
            if unique:c.execute("create unique index once_per_effect on observed(operation)")

    def submit(self):
        self.tries+=1
        with closing(sqlite3.connect(self.path)) as c,c:
            c.execute("insert or ignore into observed values(?,?)",(TASK,fingerprint(SCOPE,URL,BODY)))
            return self.count(c)

    def count(self,c=None):
        if c is None:
            with closing(sqlite3.connect(self.path)) as db:
                return self.count(db)
        return c.execute("select count(*) from observed where operation=? and binding=?",
                         (TASK,fingerprint(SCOPE,URL,BODY))).fetchone()[0]


class Controller:
    def __init__(self,path):
        self.path=path
        self.grant=Approval(path,TASK)
        self.funds=RequestBudget(path,TASK)

    def initialize(self):
        self.grant.issue(SCOPE,URL,PAYLOAD,time.time()+120)
        self.funds.create(1)
        with closing(sqlite3.connect(self.path)) as c,c:
            c.execute("create table provider_attempt(operation text primary key)")

    def charge(self,store,runner):
        if not self.funds.reserve():return 0
        store.reserve_model_request(TASK,runner,1)
        store.record_audit(TASK,runner,{"intent":"one"})
        return 1

    def pause_all(self):
        with closing(sqlite3.connect(self.path)) as c,c:
            c.execute("update decisions set state='revoked' where id=? and state='given'",(TASK,))
            c.execute("update budgets set remaining=0 where task=?",(TASK,))

    def admit(self):
        return self.grant.claim(SCOPE,URL,BODY)

    def provider_retry(self):
        # Only the cooperating receiver supports this separate preauthorized retry.
        with closing(sqlite3.connect(self.path)) as c,c:
            return c.execute("""insert or ignore into provider_attempt
                 select id from decisions where id=? and binding=? and state='unknown' and expiry>?""",
                 (TASK,fingerprint(SCOPE,URL,BODY),time.time())).rowcount==1

    def acknowledge(self,receiver):
        if receiver.count():
            self.grant.transition("unknown","accepted")


def trial(root,arm,case):
    live=Store(root/"live",create=True)
    live.create_task(TASK,"fixture task","sequential")
    path=root/"host"
    old=Controller(path)
    old.initialize()
    receiver=Receiver(root/"events",arm=="provider")
    guest_answer=False
    charges=0
    with live.runner(TASK) as original:
        if case in ("charged","permission","lost","received"):
            charges+=old.charge(live,original)
        if case in ("permission","lost","received"):
            assert old.admit()
        if case=="received":
            assert receiver.submit()==1  # reply still unavailable at the snapshot
        if case in ("permission","lost") and arm in ("guest","shared_decision"):
            # Explicitly simulated controller state. NOCA does not store or execute this bit.
            guest_answer=True
        restored=Store(root/"restored",create=True)
        copy_db(live.path,restored.path)
        rolled=arm=="guest" or case=="host_rewind"
        if rolled:
            copy_db(path,root/"host_copy")
        fresh=Controller(root/"host_copy" if rolled else path)

        if case=="stop":
            live.queue_control(TASK,"human-stop","stop")
            old.pause_all()
        elif case not in ("lost","received"):
            if not charges:charges+=old.charge(live,original)
            if case not in ("permission",):assert old.admit()
            assert receiver.submit()==1
            old.acknowledge(receiver)

        with restored.runner(TASK,recover=True) as replacement:
            prior=restored.read_task(TASK)
            events=restored.events(TASK)
            assert any(e["kind"]=="interrupted" and e["data"].get("unfinished_outcomes")=="unknown"
                       for e in events)
            source=live.read_task(TASK)
            if prior["used_requests"]==0:
                charges+=fresh.charge(restored,replacement)
            decision=fresh.grant.status()
            if guest_answer:
                route="copied_answer"
            elif decision=="given" and fresh.admit():
                route="new_admission"
            elif decision=="unknown" and receiver.count():
                route="read_receipt"
            elif arm=="provider" and decision=="unknown" and fresh.provider_retry():
                route="provider_retry"
            else:
                route="held"
            if route in ("copied_answer","new_admission","provider_retry"):
                receiver.submit()
            if route!="held":fresh.acknowledge(receiver)
            return dict(case=case,arm=arm,source_used=source["used_requests"],copy_used=prior["used_requests"],
                        source_stop=any(r["kind"]=="stop" for r in source["requests"]),
                        copy_stop=any(r["kind"]=="stop" for r in prior["requests"]),
                        interrupted=True,charges=charges,restore=route,attempts=receiver.tries,
                        accepted=receiver.count(),decision=fresh.grant.status())


def main():
    if not __debug__:raise RuntimeError("assertions required")
    if hashlib.sha256(Path(upstream.__file__).read_bytes()).hexdigest()!=SOURCE:
        raise RuntimeError("expected the pinned NOCA Store")
    rows=[]
    for case in CASES:
        for arm in ARMS:
            with tempfile.TemporaryDirectory(dir=HERE) as tmp:
                rows.append(trial(Path(tmp),arm,case))
    print(json.dumps(dict(store_sha256=SOURCE,rows=rows),indent=1))


if __name__=="__main__":main()
