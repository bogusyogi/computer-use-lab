"""Shared checkout for an approved effect and a single, bound browser POST.
The caller owns the SQLite transaction and establishes the current worker lease.
"""
import hashlib
import json
import re
import time
from urllib.parse import urlsplit
from archive_receipt import HEADER, valid


def digest(job, item, document):
    # Old, narrower consents must be reissued.
    content = ['archive-v2', job['id'], job['generation'],
               json.loads(job['goal'])['site'], item, document]
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()


def claim(db, job, item, document):
    if not db.in_transaction:
        raise RuntimeError('claim requires a write transaction')
    key = job['id'], job['generation']
    current = db.execute('select * from jobs where id=?', (key[0],)).fetchone()
    if not current or any(current[k] != job[k] for k in ('generation','epoch','goal')):
        return 'stale owner or choice'
    if current['state'] != 'ready':
        return 'the job is '+current['state']
    if db.execute("select 1 from steps where job=? and name='archive'", key[:1]).fetchone():
        return 'it has already gone out'
    now = time.time()
    changed = db.execute("""update yes set state='used' where job=? and generation=?
                          and state='given' and content=? and until>?""",
                         (*key, digest(current,item,document), now))
    if changed.rowcount != 1:
        return 'approval absent, revoked, expired or changed'
    db.execute("insert into steps values(?,'archive','sent','',?)", (key[0],now))
    return None


class SinglePost:
    """One instance per effect on a dedicated page. Only supports the lab's empty POST."""
    def __init__(self, endpoint, operation=None):
        if operation is not None and not valid(operation):
            raise ValueError("invalid operation identity")
        self.operation = operation
        self.endpoint = endpoint
        self.attempted = False
        self.pending = False
        self.error = None
        self.release = None
        self.held = False

    def __call__(self, route):
        r = route.request
        if r.method in ('GET','HEAD','OPTIONS'):
            return route.continue_()
        u = urlsplit(r.url)
        if (self.attempted or r.method != 'POST' or r.post_data_buffer or
                u._replace(query='').geturl() != self.endpoint or
                not re.fullmatch(r'press=1-[0-9]+(?:[.][0-9]+)?', u.query)):
            return route.abort()
        self.attempted = self.pending = True
        try:
            if self.release is not None and self.release(True) is not True:
                self.held = True
                return route.abort()
            self.forward(route)
        except Exception as exc:
            self.error = type(exc).__name__
            try:
                route.abort()
            except Exception:
                pass
        finally:
            self.pending = False

    def forward(self, route):
        options = {} if self.operation is None else {"headers":{HEADER:self.operation}}
        response = route.fetch(max_redirects=0, max_retries=0, timeout=5000, **options)
        if 300 <= response.status < 400:
            raise RuntimeError('redirect on mutation')
        route.fulfill(response=response)
