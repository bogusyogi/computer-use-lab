"""Opt-in inventory of installed applications. inotify gives speed, a periodic listing gives truth.

Only folders and applications named by the operator are read. A record keeps metadata, never document names or window text.
Events are hints. After a lost event, an overflow or a restart, reconcile() repairs the table from the files themselves.
"""
import configparser,ctypes,hashlib,os,select,sqlite3,struct,time
from pathlib import Path
CREATE,DELETE,CLOSE_WRITE,MOVED,OVERFLOW,IGNORED,SELF=0x100,0x200,0x8,0xC0,0x4000,0x8000,0xC00
KEEP=('Name','Exec','DBusActivatable','Actions','MimeType')
class Watch:
    def __init__(self,folders):
        self.libc=ctypes.CDLL(None,use_errno=True)
        self.fd=self.libc.inotify_init1(os.O_NONBLOCK|os.O_CLOEXEC)
        self.names={}
        for f in folders:
            wd=self.libc.inotify_add_watch(self.fd,os.fsencode(f),CREATE|DELETE|CLOSE_WRITE|MOVED|SELF)
            if wd<0:raise OSError(ctypes.get_errno(),str(f))
            self.names[wd]=Path(f)
    def read(self,timeout):
        """Returns (changed paths, complete). complete is False when the kernel dropped events."""
        if not select.select([self.fd],[],[],timeout)[0]:return [],True
        buf,out,complete=os.read(self.fd,1<<16),[],True
        while buf:
            wd,mask,_,n=struct.unpack_from('iIII',buf)
            name=buf[16:16+n].rstrip(b'\0')
            buf=buf[16+n:]
            if mask&(OVERFLOW|IGNORED|SELF):complete=False
            elif name:out.append(self.names[wd]/os.fsdecode(name))
        return out,complete
    def close(self):os.close(self.fd)
class Inventory:
    def __init__(self,store,folders,approved):
        self.db=sqlite3.connect(store,isolation_level=None)
        self.db.execute('create table if not exists app(path text primary key,id text not null,digest text not null,name text,exec text,dbus int,actions text,mime text,revision int not null)')
        self.db.execute('create table if not exists change(n integer primary key,ns int not null,kind text not null,id text not null,source text not null)')
        self.folders=[Path(f) for f in folders]
        self.approved=set(approved)
    def look(self,path,source):
        """Bring one file and its row into agreement. Returns the kind of change, or None."""
        path=Path(path)
        if path.suffix!='.desktop' or path.parent not in self.folders:return
        id=path.name
        if id not in self.approved:return
        old=self.db.execute('select digest,revision from app where path=?',(str(path),)).fetchone()
        try:
            if path.is_symlink():raise FileNotFoundError
            raw=path.read_bytes()
            c=configparser.ConfigParser(interpolation=None,strict=False)
            c.optionxform=str
            c.read_string(raw.decode())
            e=c['Desktop Entry']
        except (FileNotFoundError,KeyError,UnicodeDecodeError,configparser.Error):raw=None
        if raw is None:
            if not old:return
            self.db.execute('delete from app where path=?',(str(path),))
            kind='removed'
        else:
            d=hashlib.sha256(raw).hexdigest()
            if old and old[0]==d:return
            self.db.execute('insert or replace into app values(?,?,?,?,?,?,?,?,?)',(str(path),id,d,e.get('Name'),e.get('Exec'),e.get('DBusActivatable')=='true',e.get('Actions'),e.get('MimeType'),(old[1] if old else 0)+1))
            kind='updated' if old else 'added'
        self.db.execute('insert into change(ns,kind,id,source) values(?,?,?,?)',(time.time_ns(),kind,id,source))
        return kind
    def reconcile(self):
        """Full listing of approved names. The number of repairs is the number of events that were missed."""
        n=0
        with_rows={Path(p) for p,in self.db.execute('select path from app')}
        for p in with_rows|{f/i for f in self.folders for i in self.approved}:n+=self.look(p,'reconcile') is not None
        return n
    def forget(self,id):
        """The operator withdraws approval. Nothing about the application stays, including its history."""
        self.approved.discard(id)
        self.db.execute('pragma secure_delete=on')
        for t in ('app','change'):self.db.execute(f'delete from {t} where id=?',(id,))
        self.db.execute('vacuum')
    def rows(self):return {i:(d,r) for i,d,r in self.db.execute('select id,digest,revision from app')}
    def close(self):self.db.close()
