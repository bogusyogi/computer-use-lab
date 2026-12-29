"""Trusted host experiment with two typed synthetic commands. No transport or app driver."""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'recovery'),str(ROOT/'control'),str(ROOT/'field/reconcile'),str(ROOT/'field/wake')]
import provider
from wake import Host, NS, Receipt, valid
from evidence import EXPIRES, BASE, SCOPE, Sample
from wire import fingerprint

OPS=('archive','note')
INTENTS={op:provider.Intent(job='preview-1',operation=op,document=doc,reference=label)
         for op,doc,label in [('archive','board-4','marked:41'),('note','notebook-8','reference:41')]}


@dataclass(frozen=True)
class TargetRead:
    status:str
    line:bool|None

    def proven(self):
        return self.status=='receipt' and self.line is True


class Board:
    """An independently opened fixture store. SQLite transaction owns both effect and receipt."""
    def __init__(self,root,operation):
        self.path=Path(root)/(operation+'.sqlite')
        self.intent=INTENTS[operation]
        self.destination='https://fixture.invalid/'+self.intent.document
        self.payload=dict(id=operation,to=self.intent.document,body=provider.encoded(self.intent))
        self.body=json.dumps(self.payload,separators=(',',':')).encode()
        self.binding=fingerprint(SCOPE,self.destination,self.body)

    def initialize(self):
        with closing(provider.connect(self.path)) as db:
            provider.initialize(db,self.intent)

    def inspect(self):
        with closing(provider.connect(self.path)) as db,provider.transaction(db):
            s=db.execute('SELECT * FROM ledger').fetchone()
            if (not s['permission'] or not s['available'] or s['account']!=self.intent.account
                    or s['document']!=self.intent.document or s['history']!=self.intent.history
                    or s['grant_body']!=provider.encoded(self.intent)):
                return TargetRead('unknown',None)
            rows=db.execute('SELECT count(*) FROM content WHERE line=?',(self.intent.reference,)).fetchone()[0]
            record=db.execute('SELECT * FROM effect WHERE operation=?',(self.intent.operation,)).fetchone()
            if record and (record['intention']!=provider.encoded(self.intent)
                           or record['revision']!=self.intent.revision+1):
                return TargetRead('unknown',None)
            if record:
                return TargetRead('receipt',rows==1)
            if rows or s['revision']!=self.intent.revision or s['cancelled'] or s['clock']>=self.intent.until:
                return TargetRead('changed',rows==1)
            return TargetRead('eligible',False)

    def read(self,operation):
        if operation==self.intent.operation and self.inspect().status=='receipt':
            return Receipt(operation,self.binding)
        return None

    def submit(self,*unused):
        raise RuntimeError('the host must check release before using a receiver')

    def commit(self,delivery,rollback):
        with closing(provider.connect(self.path)) as db:
            return provider.dispatch(db,'conditional',self.intent,1,delivery,interrupt=rollback)


class Stages:
    """The caller can request admission. Only the trusted host ever drains the queue."""
    def __init__(self,root,arm,samples):
        if arm not in ('single','conditional'):
            raise ValueError('unknown policy')
        self.root=Path(root)
        self.arm=arm
        self.host={}
        for op in OPS:
            self.host[op]=Host(self.root/'host.sqlite',op,samples[op],Board(root,op))

    def initialize(self):
        for op,h in self.host.items():
            b=h.receiver
            b.initialize()
            h.approval.issue(SCOPE,b.destination,b.payload,EXPIRES)
            h.budget.create(1)
            assert h.enroll(SCOPE,b.destination,b.body)==1
        with self.host['archive'].write() as db:
            db.execute('''CREATE TABLE queue(operation TEXT PRIMARY KEY,binding BLOB NOT NULL,
                          policy TEXT NOT NULL,attempts INTEGER NOT NULL DEFAULT 0,
                          CHECK(attempts BETWEEN 0 AND 2))''')
            db.execute('''CREATE TABLE prerequisite(operation TEXT PRIMARY KEY,prior TEXT)''')
            db.executemany('INSERT INTO prerequisite VALUES (?,?)',[('archive',None),('note','archive')])

    def current(self,op):
        h=self.host[op]
        obs=h.observe()
        return valid(obs) and obs.boot==BASE.boot and obs.target==BASE.target

    def earlier(self,op):
        if op=='archive':
            return True
        h=self.host['archive']
        return self.current('archive') and h.approval.status()=='accepted' and h.receiver.inspect().proven()

    def admit(self,op,epoch,at):
        h=self.host[op]
        b=h.receiver
        if not self.current(op) or not self.earlier(op) or b.inspect().status!='eligible':
            return False
        at(op,'before')
        with h.write() as db:
            obs=h._check(db,epoch)
            if not obs:
                return False
            prior=db.execute('SELECT prior FROM prerequisite WHERE operation=?',(op,)).fetchone()
            if not prior or prior[0] and db.execute('SELECT state FROM decisions WHERE id=?',(prior[0],)).fetchone()[0]!='accepted':
                return False
            if not db.execute('SELECT 1 FROM wake_calls WHERE id=? AND request=?',(op,'plan-'+op)).fetchone():
                return False
            if not h.approval._consume(db,b.binding,'bound',obs.wall_ns/NS):
                return False
            db.execute('INSERT INTO queue(operation,binding,policy) VALUES (?,?,?)',(op,b.binding,self.arm))
            at(op,'inside')
        at(op,'admitted')
        return True

    def reserve_release(self,op,new):
        h=self.host[op]
        if not self.current(op) or not self.earlier(op) or h.receiver.inspect().status!='eligible':
            return None
        with h.write() as db:
            row=h._row(db)
            entry=db.execute('SELECT * FROM queue WHERE operation=?',(op,)).fetchone()
            q=h.observe()
            if (not row or not entry or not row['active'] or row['stopped'] or row['state']!='unknown'
                    or row['binding']!=entry['binding'] or entry['binding']!=h.receiver.binding
                    or entry['policy']!=self.arm or entry['attempts']>=2
                    or (self.arm=='single' and (not new or entry['attempts']))
                    or not valid(q) or q.target.encode()!=row['target'] or q.boot!=row['boot']
                    or q.instance!=row['instance'] or q.wall_ns<row['wall'] or q.elapsed_ns<row['elapsed']
                    or q.wall_ns>=row['expiry']*NS
                    or row['base_wall']+q.elapsed_ns-row['base_elapsed']>=row['expiry']*NS):
                return None
            db.execute('UPDATE wake SET wall=?,elapsed=? WHERE id=?',(q.wall_ns,q.elapsed_ns,op))
            db.execute('UPDATE queue SET attempts=attempts+1 WHERE operation=?',(op,))
            return entry['attempts']+1

    def advance(self,op,epoch,at,rollback=False):
        h=self.host[op]
        if not self.current(op) or not self.earlier(op):
            return 'scope held'
        if h.reconcile()=='accepted':
            return 'prior receipt'
        new=self.admit(op,epoch,at)
        delivery=self.reserve_release(op,new)
        if not delivery:
            return 'held'
        at(op,'released')
        try:
            observed=h.receiver.commit(f'{op}-{delivery}',rollback)
        except provider.Rollback:
            at(op,'rollback')
            return 'rolled back'
        if observed.appended:
            at(op,'committed')
        if h.reconcile()=='accepted':
            at(op,'proven')
            return 'proven'
        return 'unknown'

    def run(self,epochs,at=lambda a,b:None,interrupt=None):
        return [self.advance(op,epochs.get(op),at,interrupt==op) for op in OPS]

    def state(self):
        out={}
        for op,h in self.host.items():
            counters=h.status()
            read=h.receiver.inspect() if self.current(op) else TargetRead('unknown',None)
            out[op]=dict(host=counters['state'],stopped=counters['stopped'],receipt=read.status,
                         current=read.line)
        out['historical']=all(out[k]['host']=='accepted' for k in OPS)
        out['verified']=out['historical'] and all(out[k]['receipt']=='receipt' and out[k]['current']
                                                and not out[k]['stopped'] for k in OPS)
        return out


def new_samples():
    return {op:Sample() for op in OPS}
