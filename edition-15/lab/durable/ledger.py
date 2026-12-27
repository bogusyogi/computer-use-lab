"""Durable device state. SQLite enforces the invariants. Python only asks.

One process owns the store at a time (a file lock, released by the kernel at death).
Every boot is a new generation. A stale generation can neither admit nor settle.
"""
import hashlib,json,os,sqlite3,threading,time
from contextlib import contextmanager

VERSION=2   # Effects are now keyed by authorization. A version 1 store is refused: its spent effects have other keys.
DDL="""
create table meta(version int not null, generation int not null, clock_ms int not null);
create table task(id text primary key, principal text not null, session text not null unique,
  opened text not null, digest text not null, lease int not null, epoch int not null default 0,
  seq int not null default 0, revoked int not null default 0, expires_ms int not null, facts text not null default '{}');
create table request(task text not null, id text not null, principal text not null, method text not null,
  digest text not null, generation int not null, op text, outcome text, primary key(task,id));
create table operation(id text primary key, task text not null references task(id), requirement text not null,
  request text not null, generation int not null, effect text not null, resource text not null, binding text not null,
  before text not null, phase text not null check(phase in ('reserved','consumed','released','attested_applied','attested_not_applied')),
  basis text, evidence text, receipt text,
  check((phase='reserved')=(basis is null)), check((phase='consumed')=(receipt is not null)));
create table event(n integer primary key autoincrement, generation int not null, ms int not null, task text, kind text not null, detail text not null);
-- One effect for each authorization, whichever request, task, controller, route or binding asks for it.
create unique index one_effect on operation(effect) where phase<>'released';
-- An unresolved write blocks every other write to the same resource.
create unique index one_pending on operation(resource) where phase='reserved';
create trigger settled_is_final before update on operation when old.phase<>'reserved' begin select raise(abort,'settled'); end;
create trigger identity_is_final before update on operation
  when new.id<>old.id or new.effect<>old.effect or new.resource<>old.resource or new.binding<>old.binding or new.before<>old.before
  or new.task<>old.task or new.request<>old.request or new.requirement<>old.requirement or new.generation<>old.generation
  begin select raise(abort,'identity'); end;
-- A person's decision about a held write. It is kept apart from receipts, which only proof can create.
create table settlement(operation text primary key references operation(id), operator text not null, decision text not null check(decision in ('applied','not_applied')),
  evidence text not null, saw int not null, generation int not null, ms int not null);
-- What the device later proved about an operation a person had already closed. Proof never edits the decision.
create table follow(operation text primary key references settlement(operation), found text not null check(found in ('applied','never','fenced')), basis text not null, evidence text not null, ms int not null);
create trigger decided_only before update on operation
  when new.phase like 'attested%' and not exists(select 1 from settlement where operation=new.id and 'attested_'||decision=new.phase)
  begin select raise(abort,'no decision'); end;
create trigger decision_final before update on settlement begin select raise(abort,'decision'); end;
create trigger decision_keep before delete on settlement begin select raise(abort,'decision'); end;
create trigger follow_final before update on follow begin select raise(abort,'follow'); end;
create trigger follow_keep before delete on follow begin select raise(abort,'follow'); end;
create trigger keep_operation before delete on operation begin select raise(abort,'retained'); end;
create trigger keep_task before delete on task begin select raise(abort,'retained'); end;
create trigger keep_request before delete on request when old.op is not null begin select raise(abort,'retained'); end;
create trigger stop_is_final before update on task when old.revoked=1 and new.revoked=0 begin select raise(abort,'revoked'); end;
create trigger grant_is_final before update on task when new.principal<>old.principal or new.opened<>old.opened or new.digest<>old.digest
  or new.expires_ms<>old.expires_ms or new.lease<old.lease begin select raise(abort,'grant'); end;
create trigger log_append before update on event begin select raise(abort,'append only'); end;
create trigger log_keep before delete on event begin select raise(abort,'append only'); end;
"""
# Added to an older store when it is opened. handoff names each operation whose input was allowed to leave. No row in it is ever taken back.
INDEXES=("""create table if not exists handoff(operation text primary key references operation(id), generation int not null, ms int not null)""",
    "create index if not exists operation_task on operation(task)",
    "create index if not exists operation_attested on operation(resource) where phase in ('attested_applied','attested_not_applied')",
    "create index if not exists event_task on event(task,kind)")
try:
    import fcntl
    def hold(f):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
except ImportError:   # Windows. The kernel releases a byte-range lock when its process ends, as it does flock.
    import msvcrt
    def hold(f):
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as e:raise BlockingIOError from e
def canon(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(value):return hashlib.sha256(canon(value).encode()).hexdigest()
def resource_key(b):return digest([b['account'],b['object']])

class Busy(Exception):pass
class Stale(Exception):pass

class Ledger:
    durability='full'   # Every commit reaches the disk before the device goes on.
    def __init__(self,path):
        self.owner=self.claim(path)
        os.close(os.open(path,os.O_CREAT|os.O_RDWR,0o600))   # The journal holds sessions. SQLite gives its side files the same mode.
        self.lock=threading.RLock()
        self.db=sqlite3.connect(path,isolation_level=None,check_same_thread=False)
        self.db.row_factory=sqlite3.Row
        for p in ('journal_mode=wal','synchronous='+self.durability,'foreign_keys=on','busy_timeout=2000'):self.db.execute('pragma '+p)
        self.generation=None
        self.high=0   # The latest time this process has seen.
        if self.db.execute('pragma quick_check').fetchone()[0]!='ok':raise sqlite3.DatabaseError('store failed its integrity check')
        with self.tx(boot=True) as db:
            if not db.execute("select count(*) from sqlite_master where type='table' and name='meta'").fetchone()[0]:
                # execscript would commit the open transaction, so split on the statement boundary instead.
                buffer=''
                for line in DDL.splitlines():
                    buffer+=line+'\n'
                    if sqlite3.complete_statement(buffer):
                        db.execute(buffer)
                        buffer=''
                db.execute('insert into meta values(?,0,0)',(VERSION,))
            if db.execute('select version from meta').fetchone()[0]!=VERSION:raise sqlite3.DatabaseError('unknown store version')
            for index in INDEXES:db.execute(index)
            db.execute('update meta set generation=generation+1')
            self.generation=db.execute('select generation from meta').fetchone()[0]
            # Any view or lease issued before this boot is void.
            db.execute('update task set lease=lease+1')
            self.log(db,None,'boot',{})
    def claim(self,path):
        owner=open(str(path)+'.lock','a')
        try:hold(owner)
        except BlockingIOError:
            owner.close()
            raise Busy('another process owns this store')
        return owner
    @contextmanager
    def tx(self,boot=False):
        with self.lock:
            self.db.execute('begin immediate')
            try:
                if not boot and self.db.execute('select generation from meta').fetchone()[0]!=self.generation:raise Stale
                yield self.db
            except BaseException:
                self.db.execute('rollback')
                # Refusing an expired task rolls back too. The time it was refused at must not be forgotten with it.
                try:
                    if self.high:self.db.execute('update meta set clock_ms=max(clock_ms,?)',(self.high,))
                except sqlite3.Error:pass
                raise
            self.db.execute('commit')
    def log(self,db,task,kind,detail):
        db.execute('insert into event(generation,ms,task,kind,detail) values(?,?,?,?,?)',(self.generation,time.time_ns()//10**6,task,kind,canon(detail)))
    def now(self,db):
        """Wall clock that never runs backwards, so a rollback cannot revive an expired grant."""
        self.high=max(self.high,time.time_ns()//10**6)
        db.execute('update meta set clock_ms=max(clock_ms,?)',(self.high,))
        return db.execute('select clock_ms from meta').fetchone()[0]
    def close(self):
        with self.lock:self.db.close()   # Waits for a request thread that is inside a transaction.
        self.owner.close()
    # Rows
    def task(self,db,id):return db.execute('select * from task where id=?',(id,)).fetchone()
    def bump(self,db,id,col='seq'):
        db.execute(f'update task set {col}={col}+1 where id=?',(id,))
        return self.task(db,id)[col]
    def operations(self,db,task):return db.execute('select * from operation where task=? order by rowid',(task,)).fetchall()
    def reserved(self,db):return db.execute("select * from operation indexed by one_pending where phase='reserved' order by rowid").fetchall()
    # Transitions
    def prune(self,db,task,cap):
        """Keeps the newest cap requests that started no operation. A request that did is never dropped."""
        db.execute('delete from request where task=? and op is null and rowid not in (select rowid from request where task=? and op is null order by rowid desc limit ?)',(task,task,cap))
    def link(self,db,op,task,request,asked):
        """Records which request started the operation. Pruning may have taken its row during admission, and a stop or
        status may since have used the same ID. The act keeps the ID: the other request started nothing and is replaced."""
        if not db.execute("update request set op=? where task=? and id=? and method='act' and digest=?",(op,task,request,asked[1])).rowcount:
            db.execute('delete from request where task=? and id=? and op is null',(task,request))
            db.execute("insert into request(task,id,principal,method,digest,generation,op) values(?,?,?,'act',?,?,?)",(task,request,asked[0],asked[1],self.generation,op))
    def reserve(self,db,op,task,requirement,request,binding,before,authorization,asked):
        """Returns False if any live effect or unresolved write already holds the slot."""
        try:
            db.execute("insert into operation values(?,?,?,?,?,?,?,?,?,'reserved',null,null,null)",(op,task,requirement,request,self.generation,
                       self.effect(binding,op,authorization),self.resource(binding,op),canon(binding),canon(before)))
        except sqlite3.IntegrityError as e:
            if 'UNIQUE' in str(e):return False
            raise
        self.link(db,op,task,request,asked)
        self.log(db,task,'reserved',dict(op=op,request=request))
        return True
    # The host's authorization is the whole effect identity. The request, task, route and controller are deliberately absent.
    def effect(self,binding,op,authorization):return authorization
    def resource(self,binding,op):return resource_key(binding)
    def consume(self,db,op,basis,evidence,receipt):
        n=db.execute("update operation set phase='consumed',basis=?,evidence=?,receipt=? where id=? and phase='reserved'",
                     (basis,canon(evidence),canon(receipt),op)).rowcount
        assert n==1
        self.log(db,receipt['task'],'consumed',dict(op=op,basis=basis))
    def hand(self,db,op):db.execute('insert into handoff values(?,?,?)',(op,self.generation,self.now(db)))
    def handed(self,db,task):return [r[0] for r in db.execute('select h.operation from handoff h join operation o on o.id=h.operation where o.task=? order by h.rowid',(task,))]
    def held_version(self,db,op,task):
        """Changes whenever the device learns something new about a held operation, and after every restart that looks again."""
        rows=db.execute("select n,detail from event where task=? and kind in ('reserved','held') order by n desc",(task,))
        return next(r['n'] for r in rows if json.loads(r['detail'])['op']==op)
    def attest(self,db,op,task,operator,decision,evidence,saw):
        db.execute('insert into settlement values(?,?,?,?,?,?,?)',(op,operator,decision,canon(evidence),saw,self.generation,self.now(db)))
        n=db.execute("update operation set phase=?,basis='operator_decision' where id=? and phase='reserved'",('attested_'+decision,op)).rowcount
        assert n==1
        self.log(db,task,'attested',dict(op=op,operator=operator,decision=decision))
    def outstanding(self,db,resource):
        """Closed by a person, with no proof yet about the input. It may still arrive."""
        return db.execute("select o.* from operation o indexed by operation_attested left join follow f on f.operation=o.id where o.resource=? and o.phase in ('attested_applied','attested_not_applied') and f.operation is null",(resource,)).fetchall()
    def unproven(self,db):return db.execute("select o.* from operation o indexed by operation_attested left join follow f on f.operation=o.id where o.phase in ('attested_applied','attested_not_applied') and f.operation is null order by o.rowid").fetchall()
    def release(self,db,op,task,basis,evidence):
        """Only for authoritative proof that this operation did not and cannot take effect."""
        n=db.execute("update operation set phase='released',basis=?,evidence=? where id=? and phase='reserved'",(basis,canon(evidence),op)).rowcount
        assert n==1
        self.log(db,task,'released',dict(op=op,basis=basis))
