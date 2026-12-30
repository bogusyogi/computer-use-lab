"""One request and response in flight. No network or model service."""
import sys,os,json,time,sqlite3,resource,hashlib,re,mmap,functools
from pathlib import Path
base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/'pointing'),str(base.parent/'requests')]
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
from sources import offline,point
sys.addaudithook(offline)
mode,source,index=sys.argv[1:]
if mode!='rules':
    from retrieve import ranked,predict,unit,DIGEST
if mode=='build':
    with open(source,'rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=DIGEST:raise ValueError('source')
        with mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
            at=data.find(b'"vectors":{')
            assert at>0
            db=sqlite3.connect(index)
            db.execute('create table words(word text primary key,pos integer,len integer) without rowid')
            matches=re.compile(rb'"([a-z0-9]+)":(\[[^\]]+\])').finditer(data,at)
            with db:
                db.executemany('insert into words values(?,?,?)',((m[1].decode(),m.start(2),len(m[2])) for m in matches))
            print(json.dumps(dict(entries=db.execute('select count(*) from words').fetchone()[0],
                bytes=os.stat(index).st_size,cpu=time.process_time_ns(),peak=resource.getrusage(0).ru_maxrss)))
    sys.exit()
class Lazy:
    def __init__(self):
        self.file=open(source,'rb')
        self.db=sqlite3.connect(Path(index).resolve().as_uri()+'?mode=ro',uri=True)
    @functools.lru_cache(512)
    def lookup(self,key):
        r=self.db.execute('select pos,len from words where word=?',(key,)).fetchone()
        if r is None:return None
        self.file.seek(r[0])
        return unit(json.loads(self.file.read(r[1]))[:100])
    def __contains__(self,key):return self.lookup(key) is not None
    def __getitem__(self,key):return self.lookup(key)
vec=Lazy() if mode=='wink' else None
for line in sys.stdin:
    t=json.loads(line)
    if t is None:
        print(json.dumps([time.process_time_ns(),resource.getrusage(0).ru_maxrss,
              vec.lookup.cache_info().misses if vec else 0]),flush=True)
        continue
    result,why=point.code(t)
    if mode!='rules' and result=='ask':
        result=predict(result,ranked(t,why,vec),(.70,.25) if vec else (.50,.30))
    print(json.dumps(result),flush=True)
