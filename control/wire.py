"""Durable, one-attempt admission for the lab mail endpoint. Keep this DB on the host.
Issue is a trusted approval operation. A browser only gets an existing decision.
"""
from contextlib import closing
import hashlib
import json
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
        return self.transition('given','revoked')

    def transition(self, old, new):
        with closing(self.connect()) as db:
            return db.execute('update decisions set state=? where id=? and state=?',
                              (new,self.decision,old)).rowcount==1

    def claim(self, scope, url, body):
        key=fingerprint(scope,url,body)
        with closing(self.connect()) as db:
            db.execute('begin immediate')
            count=db.execute("""update decisions set state='unknown'
                where id=? and binding=? and state='given' and expiry>?""",
                (self.decision,key,time.time())).rowcount
            db.commit()
            return count==1

    def status(self):
        with closing(self.connect()) as db:
            return db.execute('select state from decisions where id=?',(self.decision,)).fetchone()[0]


class MailGate:
    """Install on the dedicated fixture page after it has loaded. Reject every other request."""
    def __init__(self, approval, scope):
        self.approval, self.scope=approval,dict(scope)

    async def __call__(self, route):
        r=route.request
        try:
            if r.method!='POST' or not r.post_data_buffer or not self.approval.claim(
                    self.scope,r.url,r.post_data_buffer):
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
