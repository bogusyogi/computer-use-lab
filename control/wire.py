"""Durable, one-attempt admission for the lab mail endpoint. Keep this DB on the host.
Issue is a trusted approval operation. A browser only gets an existing decision.
"""
from contextlib import closing
import hashlib
import json
import math
import sqlite3
import time


def fingerprint(scope, url, body):
    fields = [scope, 'POST', url, hashlib.sha256(body).hexdigest()]
    return hashlib.sha256(json.dumps(fields,sort_keys=True,allow_nan=False).encode()).digest()


class Approval:
    def __init__(self, path, decision):
        self.path, self.decision = path, decision

    def connect(self):
        db = sqlite3.connect(self.path, isolation_level=None, timeout=2)
        db.execute('pragma synchronous=full')
        return db

    def issue(self, scope, url, message, until):
        if type(until) not in (int,float) or not math.isfinite(until):
            raise ValueError('invalid expiry')
        if set(scope) != {'actor','account','chat','verb'} or scope['verb']!='send':
            raise ValueError('expected a scoped send')
        if set(message) != {'id','to','body'} or not all(
                isinstance(v,str) and v for v in [self.decision,url,*scope.values(),*message.values()]):
            raise ValueError('incomplete approval')
        body=json.dumps({k:message[k] for k in ('id','to','body')},
                        ensure_ascii=False,separators=(',',':')).encode()
        key=fingerprint(scope,url,body)
        with closing(self.connect()) as db:
            db.execute('''create table if not exists decisions(
                id text primary key, binding blob not null, expiry real not null, state text not null)''')
            db.execute("""insert into decisions values(?,?,?,'given')
                on conflict(id) do nothing""",(self.decision,key,until))
            if db.execute('select binding from decisions where id=?',(self.decision,)).fetchone()[0]!=key:
                raise ValueError('decision already bound')

    def revoke(self):
        with closing(self.connect()) as db:
            return db.execute("""update decisions set state='revoked'
                              where id=? and state in ('given','bound')""",(self.decision,)).rowcount==1

    def transition(self, old, new):
        if (old,new) not in (('given','revoked'),('unknown','accepted')):
            raise ValueError('unsupported decision transition')
        with closing(self.connect()) as db:
            return db.execute('update decisions set state=? where id=? and state=?',
                              (new,self.decision,old)).rowcount==1

    def transfer(self):
        """Trusted host only. Advance the owner before allowing a restored runner."""
        with closing(self.connect()) as db:
            db.execute('begin immediate')
            db.execute('create table if not exists owners(id text primary key, epoch integer not null)')
            if not db.execute("select 1 from decisions where id=? and state='given'",(self.decision,)).fetchone():
                return None
            db.execute("""insert into owners values(?,1)
                        on conflict(id) do update set epoch=epoch+1""",(self.decision,))
            epoch=db.execute('select epoch from owners where id=?',(self.decision,)).fetchone()[0]
            db.commit()
            return epoch

    def claim(self, scope, url, body):
        return self.claim_current(scope,url,body,None)

    def claim_current(self, scope, url, body, epoch):
        key=fingerprint(scope,url,body)
        with closing(self.connect()) as db:
            db.execute('begin immediate')
            if db.execute("select 1 from sqlite_master where type='table' and name='owners'").fetchone():
                row=db.execute('select epoch from owners where id=?',(self.decision,)).fetchone()
            else:
                row=None
            if (row is not None and (type(epoch) is not int or row[0]!=epoch)) or (row is None and epoch is not None):
                return False
            claimed=self._consume(db,key,'given',time.time())
            db.commit()
            return claimed

    def _consume(self, db, key, state, now):
        """Inside the trusted host transaction only. Bound grants require the wake controller."""
        if not db.in_transaction or state not in ('given','bound'):
            raise RuntimeError('expected a checked decision inside a host transaction')
        return db.execute("""update decisions set state='unknown'
                where id=? and binding=? and state=? and expiry>?""",
                (self.decision,key,state,now)).rowcount==1

    def status(self):
        with closing(self.connect()) as db:
            return db.execute('select state from decisions where id=?',(self.decision,)).fetchone()[0]


class MailGate:
    """Install on the dedicated fixture page after it has loaded. Reject every other request."""
    def __init__(self, approval, scope, *, owner_epoch=None):
        # The host pins this at route creation. Never refresh a stale worker
        # from the ledger or take the generation from page-supplied fields.
        self.owner_epoch=owner_epoch
        self.approval, self.scope=approval,dict(scope)

    async def __call__(self, route):
        r=route.request
        try:
            if r.method!='POST' or not r.post_data_buffer or not self.approval.claim_current(
                    self.scope,r.url,r.post_data_buffer,self.owner_epoch):
                return await route.abort()
            response=await route.fetch(max_retries=0,max_redirects=0,timeout=5000)
            # Only the fixture's specific acknowledgement proves acceptance here.
            if response.status!=200 or await response.body()!=b'sent':
                return await route.abort()
            self.approval.transition('unknown','accepted')
            await route.fulfill(response=response)
        except Exception:
            # Even a lost reply or a crash leaves the claim unavailable for retry.
            await route.abort()
