"""A compact directory cache. The provider publishes revision information separately."""
import json
from pathlib import Path
import re
import sqlite3
import time

PREFIX='application/x-cua-'
ENTRY=re.compile(r'app([0-9]{4})\.desktop')
MARKER='TRANSIENT-TEST-CAPTION-'


def read_entry(path):
    from gi.repository import Gio
    match=ENTRY.fullmatch(path.name)
    if not match or not path.is_file():return None
    app=Gio.DesktopAppInfo.new_from_filename(str(path))
    if not app:raise ValueError('parse failed')
    if app.get_is_hidden() or app.get_nodisplay():return None
    identity=int(match[1])
    revision=app.get_string('X-Fixture-Revision')
    kinds=[s.removeprefix(PREFIX) for s in (app.get_supported_types() or []) if s.startswith(PREFIX)]
    if len(kinds)!=1 or not revision.isdecimal():raise ValueError('entry contract')
    return identity,int(revision),kinds[0]


def cache(path):
    c=sqlite3.connect(path)
    c.executescript('create table apps(id integer primary key, revision integer, kind text);'
                    'create index by_kind on apps(kind);')
    return c


def lookup(c,op):
    return [list(pair) for pair in c.execute('select id,revision from apps where kind=? order by id',(op,))]


def statpath(path):
    return sum(f.stat().st_size for f in path.parent.glob(path.name+'*') if f.is_file())


class Client:
    def __init__(self,where,method):
        from gi.repository import Gio,GLib
        self.file=Gio.File
        self.context=GLib.MainContext.default()
        self.kind=method
        self.dir=where/'applications'
        self.path=where/'worker.sqlite'
        self.controller=None
        self.count=0
        self.counters={s:0 for s in ('opens','updates','scans','deltas','stamp','direct','gaps','notifications','flushes')}
        self.stream=[]
        self.pending=set()
        self.monitor=None
        self.db=None
        if method in ('journal','direct'):
            self.controller=sqlite3.connect((where/'provider.sqlite').as_uri()+'?mode=ro',uri=True)
        if method=='watch':self.attach()
        if method not in ('fresh','direct'):
            self.db=cache(self.path)
            self.rebuild()
            if method=='journal':
                self.version=self.stamp()
                self.next_seq=self.version[1]

    def attach(self):
        from gi.repository import Gio
        self.monitor=self.file.new_for_path(str(self.dir)).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES,None)
        self.monitor.set_rate_limit(1)
        self.monitor.connect('changed',self.event)

    def event(self,monitor,before,after,event):
        touched=[]
        for item in (before,after):
            if item:
                m=ENTRY.fullmatch(item.get_basename())
                if m:
                    key=int(m[1])
                    self.pending.add(key)
                    touched.append(key)
        if touched:
            self.stream.append([self.count,event.value_nick,touched])
            self.counters['notifications']+=1

    def suspend(self):
        if self.monitor:
            self.monitor.cancel()
            self.monitor=None

    def resume(self):
        if self.kind=='watch':self.attach()

    def stamp(self):
        self.counters['stamp']+=1
        return self.controller.execute('select epoch,seq from marker').fetchone()

    def scan(self):
        self.counters['scans']+=1
        for f in sorted(self.dir.glob('app*.desktop')):
            self.counters['opens']+=1
            item=read_entry(f)
            if item:yield item

    def rebuild(self):
        with self.db:
            self.db.execute('delete from apps')
            self.db.executemany('insert into apps values(?,?,?)',self.scan())

    def update(self,keys):
        ids=sorted(set(keys))
        if not ids:return
        with self.db:
            for i in ids:
                p=self.dir/f'app{i:04}.desktop'
                self.counters['updates']+=1
                self.counters['opens']+=int(p.exists())
                self.db.execute('delete from apps where id=?',(i,))
                row=read_entry(p)
                if row:self.db.execute('insert into apps values(?,?,?)',row)

    def sync(self):
        version=self.stamp()
        if version==self.version:return
        changes=self.controller.execute('select seq,id from updates where seq>? order by seq',(self.next_seq,)).fetchall()
        if version[0]!=self.version[0] or [s for s,_ in changes]!=list(range(self.next_seq+1,version[1]+1)):
            self.counters['gaps']+=1
            self.rebuild()
        else:
            self.counters['deltas']+=len(changes)
            self.update(i for s,i in changes)
        self.version=version
        self.next_seq=version[1]

    def flush(self):
        self.counters['flushes']+=1
        while self.context.pending():self.context.iteration(False)
        self.update(self.pending)
        self.pending.clear()

    def choose(self,op):
        if self.kind=='fresh':answer=sorted([[i,v] for i,v,t in self.scan() if t==op])
        elif self.kind=='direct':
            self.counters['direct']+=1
            answer=lookup(self.controller,op)
        else:
            if self.kind=='watch':self.flush()
            if self.kind=='periodic' and self.count and self.count%6==0:self.rebuild()
            if self.kind=='journal':self.sync()
            answer=lookup(self.db,op)
        self.count+=1
        return answer

    def idle(self):
        from gi.repository import GLib
        loop=GLib.MainLoop()
        def report():
            if self.kind=='periodic':self.rebuild()
            if self.kind=='watch':self.flush()
            return True
        def end():
            loop.quit()
            return False
        timer=GLib.timeout_add(200,report) if self.kind in ('watch','periodic') else None
        GLib.timeout_add(930,end)
        loop.run()
        if timer:GLib.source_remove(timer)

    def close(self):
        self.suspend()
        if self.db:self.db.close()
        if self.controller:self.controller.close()
