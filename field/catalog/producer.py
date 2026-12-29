"""Publish only disposable fixture metadata and supply a bounded cooperation journal."""
import json
import os
from pathlib import Path
import sqlite3
import time
from library import MARKER,cache,statpath,read_entry,PREFIX


def write(directory,item):
    i,v,kind,show=item
    dst=directory/f'app{i:04}.desktop'
    if not show:
        dst.unlink()
        return
    extra={1:'',2:'Hidden=true',3:'NoDisplay=true'}[show]
    data=f"""[Desktop Entry]
Type=Application
Name=Sample {i:04}
Exec=/usr/bin/true
X-Fixture-Revision={v}
MimeType={PREFIX}{kind};
{extra}
"""
    temp=directory/'pending.tmp'
    temp.write_text(data)
    os.replace(temp,dst)


def put(c,event):
    i,v,kind,show=event
    c.execute('delete from apps where id=?',(i,))
    if show==1:c.execute('insert into apps values(?,?,?)',(i,v,kind))


def publish(c,directory,changes,new_epoch=False):
    if not changes and not new_epoch:return [0,0,0,0]
    start=time.perf_counter_ns()
    base=time.process_time_ns()
    for event in changes:write(directory,event)
    files=time.perf_counter_ns()
    fcpu=time.process_time_ns()
    with c:
        if new_epoch:
            c.execute('update marker set epoch=epoch+1,seq=0')
            c.execute('delete from updates')
        for event in changes:
            put(c,event)
            c.execute('update marker set seq=seq+1')
            c.execute('insert into updates select seq,? from marker',(event[0],))
        c.execute('delete from updates where seq<=(select seq-4 from marker)')
    return [files-start,fcpu-base,time.perf_counter_ns()-files,time.process_time_ns()-fcpu]


def init(base,items):
    directory=base/'applications'
    directory.mkdir()
    start=time.perf_counter_ns()
    t0=time.process_time_ns()
    for key in sorted(items):write(directory,items[key])
    f=time.perf_counter_ns()
    cpu=time.process_time_ns()
    path=base/'provider.sqlite'
    c=cache(path)
    c.executescript('create table marker(epoch integer,seq integer);insert into marker values(1,0);'
                    'create table updates(seq integer primary key,id integer);')
    with c:
        for event in items.values():put(c,event)
    return c,dict(files_ns=f-start,files_cpu_ns=cpu-t0,mirror_ns=time.perf_counter_ns()-f,
                  mirror_cpu_ns=time.process_time_ns()-cpu,mirror_bytes=statpath(path))


def storage(base,size,extra):
    # Counterfactual only. These are generated strings, never derived from any installed application.
    path=base/('tree.sqlite' if extra else 'compact.sqlite')
    st=time.perf_counter_ns()
    cpu=time.process_time_ns()
    c=cache(path)
    if extra:c.execute('create table snapshot(app integer primary key, json text)')
    with c:
        for i in range(size):
            item=read_entry(base/'applications'/f'app{i:04}.desktop')
            c.execute('insert into apps values(?,?,?)',item)
            if extra:
                tree=[{'role':'button','id':j,'title':MARKER+f'{i}-{j}','rectangle':[20,j*34,160,30]}
                       for j in range(80)]
                c.execute('insert into snapshot values(?,?)',(i,json.dumps(tree,separators=(',',':'))))
    c.close()
    return dict(elapsed_ns=time.perf_counter_ns()-st,cpu_ns=time.process_time_ns()-cpu,
                retained=MARKER.encode() in path.read_bytes(),bytes=statpath(path))
