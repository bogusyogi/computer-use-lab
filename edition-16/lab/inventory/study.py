"""Churn a private application folder and compare the inventory with the files. Real inotify, synthetic desktop files.

python3 -B study.py OUTPUT      Three arms see the same 400 changes: events only, listing only, and events with listing.
Faults: the watcher sleeps through a burst, the kernel queue overflows, and the process restarts with a stale store.
"""
import hashlib,json,os,random,statistics,sys,tempfile,time
from pathlib import Path
from inventory import Inventory,Watch
APPS=[f'app{i:02}.desktop' for i in range(20)]
def body(n):return f'[Desktop Entry]\nType=Application\nName=Lab {n}\nExec=lab {n}\nActions=new;save;\n'
def truth(d):return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.glob('*.desktop') if p.name in APPS}
def change(d,rng,n):
    p=d/rng.choice(APPS)
    if p.exists() and rng.random()<.3:p.unlink()
    elif rng.random()<.5:p.write_text(body(n))
    else:   # Package managers write a temporary file and rename it.
        t=d/f'.{p.name}.tmp'
        t.write_text(body(n))
        t.rename(p)
    return p
def arm(kind,tmp):
    d=Path(tmp)/kind
    d.mkdir()
    (d/'private.desktop').write_text(body('never approved'))
    rng=random.Random(13)
    inv=Inventory(Path(tmp)/(kind+'.db'),[d],APPS)
    w=Watch([d]) if kind!='listing' else None
    lag,wrong,repairs,reads=[],[],0,0
    def absorb():
        nonlocal repairs
        if not w:return
        while True:
            paths,complete=w.read(0)
            for p in paths:inv.look(p,'event')
            if not complete and kind=='both':repairs+=inv.reconcile()
            if not paths and complete:return
    phases=[]
    for phase in ('steady','slept','restarted','overflow'):
        for n in range(100):
            t=time.perf_counter_ns()
            change(d,rng,f'{phase}-{n}')
            if phase=='steady':
                absorb()
                if w:lag.append((time.perf_counter_ns()-t)/1e6)
        if phase=='restarted':
            # Everything above happened while the process was down. The new watch has no memory of it.
            inv.close()
            if w:w.close()
            inv=Inventory(Path(tmp)/(kind+'.db'),[d],APPS)
            w=Watch([d]) if w else None
        if phase=='overflow' and w:
            limit=int(Path('/proc/sys/fs/inotify/max_queued_events').read_text())
            noise=d/'noise'
            for i in range(limit//2+100):   # Create and delete are two events each.
                noise.touch()
                noise.unlink()
            for n in range(20):change(d,rng,f'lost-{n}')
        absorb()
        have,real={k:v[0] for k,v in inv.rows().items()},truth(d)
        before=sum(have.get(k)!=real.get(k) for k in APPS)
        t=time.perf_counter_ns()
        fixed=inv.reconcile() if kind!='events' else 0
        ms=(time.perf_counter_ns()-t)/1e6
        have={k:v[0] for k,v in inv.rows().items()}
        phases.append(dict(phase=phase,wrong_before_listing=before,repaired=fixed,wrong_after=sum(have.get(k)!=real.get(k) for k in APPS),listing_ms=round(ms,3)))
    seen=inv.db.execute("select count(*) from app where id='private.desktop'").fetchone()[0]
    t=time.perf_counter_ns()
    for _ in range(1000):inv.db.execute('select exec from app where id=?',(APPS[0],)).fetchone()
    lookup=(time.perf_counter_ns()-t)/1e9
    victim=next(iter(inv.rows()))
    marker=inv.db.execute('select name from app where id=?',(victim,)).fetchone()[0].encode()
    inv.forget(victim)
    inv.reconcile()
    gone=victim not in inv.rows()
    inv.close()
    left=marker in (Path(tmp)/(kind+'.db')).read_bytes()
    return dict(variant=kind,phases=phases,event_lag_ms=dict(median=round(statistics.median(lag),3),worst=round(max(lag),3)) if lag else None,lookup_ms=round(lookup,4),
                repaired_after_overflow=repairs if kind=='both' else None,unapproved_rows=seen,forgotten=gone and not left)
def main(out):
    with tempfile.TemporaryDirectory(prefix='cu-inventory-') as tmp:rows=[arm(k,tmp) for k in ('events','listing','both')]
    with Path(out).open('x') as f:json.dump(dict(queue=int(Path('/proc/sys/fs/inotify/max_queued_events').read_text()),rows=rows),f,indent=1)
    for r in rows:print(json.dumps(r))
if __name__=='__main__':main(sys.argv[1])
