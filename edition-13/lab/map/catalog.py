"""Small local shape store exercised by replay. It has no method for sending input."""
import sqlite3,json,sys
from pathlib import Path
from contextlib import closing
from tempfile import TemporaryDirectory

class Map:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.live={}
        self.db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE IF NOT EXISTS owner(
                scope TEXT PRIMARY KEY, revision TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS node(
                scope TEXT REFERENCES owner(scope) ON DELETE CASCADE,
                address TEXT, role TEXT, label TEXT,
                PRIMARY KEY(scope,address));
            CREATE INDEX IF NOT EXISTS labels ON node(scope,label);
            CREATE TABLE IF NOT EXISTS command(
                scope TEXT REFERENCES owner(scope) ON DELETE CASCADE,
                placement TEXT, name TEXT, argument TEXT, state_type TEXT,
                PRIMARY KEY(scope,placement,name));""")
    def close(self):self.db.close()
    def reconcile(self,scope,revision):
        with self.db:
            row=self.db.execute("select revision from owner where scope=?",(scope,)).fetchone()
            if row and row[0]==revision:return 'unchanged'
            self.live.pop(scope,None)
            self.db.execute('delete from owner where scope=?',(scope,))
            if revision is None:return 'removed'
            self.db.execute("insert into owner values (?,?)",(scope,revision))
            return 'invalidated' if row else 'added'
    def update(self,scope,revision,nodes,commands,trusted_labels):
        # Inputs are from one locally enrolled app. Whitelist means vetted static UI words.
        with self.db:
            if (revision,)!=self.db.execute("select revision from owner where scope=?",(scope,)).fetchone():
                raise ValueError('revision drift')
            self.db.execute('delete from node where scope=?',(scope,))
            self.db.execute('delete from command where scope=?',(scope,))
            self.db.executemany('insert into node values (?,?,?,?)',
              [(scope,json.dumps(n['path']),n['role'],n['label'] if n['label'] in trusted_labels else '')
               for n in nodes if isinstance(n['path'],list) and all(type(i)==int and i>=0 for i in n['path'])
               and n['role'] in {'button','menu item','toggle button','menu','check menu item','radio menu item'}])
            self.db.executemany('insert into command values (?,?,?,?,?)',
                [(scope,k,x['action'],x['parameter'],x['state']) for k,batch in commands.items() for x in batch])
    def search(self,scope,label):
        return list(self.db.execute('select role,address from node where scope=? and label=? and label<>"" order by address',(scope,label)))
    def observe(self,scope,epoch,seq,rows,baseline=False):
        if not self.db.execute('select 1 from owner where scope=?',(scope,)).fetchone():return 'unenrolled'
        last=self.live.get(scope)
        if last and (epoch,seq)<=last[:2]:return 'stale'
        if not baseline and (not last or last[0]!=epoch or last[1]+1!=seq or last[2] is None):
            self.live[scope]=(epoch,seq,None)
            return 'resync'
        self.live[scope]=(epoch,seq,rows)
        return 'current'
    def frontier(self,scope):
        current=self.live.get(scope)
        return current[2] if current else None

def demo():
    root=Path(__file__).parent
    src=json.loads((root/'native.json').read_text())
    actions=json.loads((root/'actions.json').read_text())
    scope='local/test-profile/editor'
    with TemporaryDirectory() as d:
        path=Path(d)/'cache.db'
        with closing(Map(path)) as db:
            assert db.reconcile(scope,'1')=='added'
            # The sample corpus is a controlled blank editor with no user documents.
            fake=dict(role='button',label='private-canary',path=[999])
            db.update(scope,'1',src['shape']+[fake],actions['snapshot'],{x['label'] for x in src['shape']})
            assert not db.search(scope,'private-canary')
            assert db.observe(scope,1,1,src['rows'][0],True)=='current'
            assert db.observe(scope,1,3,src['rows'][2])=='resync' and db.frontier(scope) is None
            assert db.observe(scope,1,2,src['rows'][1])=='stale'
            assert db.observe(scope,1,4,src['rows'][2],True)=='current'
            assert db.frontier(scope)['hidden']
        with closing(Map(path)) as db:
            assert db.frontier(scope) is None
            candidates=db.search(scope,'Save')
            assert len(candidates)==2 and not db.search('another profile','Save')
            assert db.reconcile(scope,'1')=='unchanged'
            assert db.reconcile(scope,'2')=='invalidated' and not db.search(scope,'Save')
            assert db.reconcile(scope,None)=='removed'
            assert db.observe(scope,1,5,{},True)=='unenrolled'
            print('PASS • two Save locations persisted, live data expired, gap held, revision and removal purged records')
if __name__=='__main__':demo()

