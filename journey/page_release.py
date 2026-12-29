"""Last local admission for a two-step page correction. The browser is a separate receiver."""
import json
import navigation as nav

TABLE = """create table if not exists correction_release(
    id integer primary key, binding text not null, owner text, until_ns integer, released integer);
"""


def _snapshot(c,seq):
    return c.execute("""select d.id,d.step,d.state,p.parent,p.source,p.host,p.epoch,p.opened
        from doing d join page_context p using(id) where d.id=?""",(seq,)).fetchone()


def _binding(row,source):
    return nav.digest([row[k] for k in ('id','step','parent','source','host','epoch','opened')]
                      +[source['id'],source['step'],source['note'],source['ticket'],source['opened']])


def bind(c,answer,voice):
    """Called inside the original final-turn transaction. Never accept an owner from the caller."""
    if not c.in_transaction:raise RuntimeError('registration needs a transaction')
    owner=expires=None
    if voice:
        slot=c.execute('select owner,expires from voice_input where one=1').fetchone()
        owner,expires=slot['owner'],slot['expires']
        if not owner or type(expires) is not int:raise RuntimeError('turn lost')
    for seq in answer['ids']:
        row=_snapshot(c,seq)
        source,_=nav.selected(c,row['source'],row['host'],row['epoch'],row['opened'])
        c.execute('insert into correction_release(id,binding,owner,until_ns) values(?,?,?,?)',
                  (seq,_binding(row,source),owner,expires))
    return answer


def issue(c,claimed,route,runtime,now):
    """One transaction, immediately before browser input. Call with a fresh host clock reading."""
    if not c.in_transaction:raise RuntimeError('release needs a transaction')
    def hold():
        raise nav.Hold('correction no longer current or already released')
    row=_snapshot(c,claimed['id'])
    permit=c.execute('select * from correction_release where id=?',(claimed['id'],)).fetchone()
    slot=c.execute('select stop_epoch,host,owner from voice_input where one=1').fetchone()
    if (not row or not permit or not slot or row['state']!='running' or permit['released'] is not None
            or row['source'] is None or not nav.recent(row,runtime,slot['stop_epoch'],now)
            or any(row[k]!=claimed[k] for k in ('step','source','parent','host','epoch','opened'))):
        hold()
    if permit['owner'] is not None:
        if (slot['host']!=runtime or slot['owner']!=permit['owner']
                or type(permit['until_ns']) is not int or now>=permit['until_ns']):
            hold()
    try:source,note=nav.selected(c,row['source'],runtime,slot['stop_epoch'],now)
    except ValueError:hold()
    if permit['binding']!=_binding(row,source) or note['route']!=route:hold()
    parent=_snapshot(c,row['parent'])
    if not parent or parent['state']!='done':hold()
    if json.loads(row['step'])==['back']:
        if parent['id']!=source['id']:hold()
    else:
        if (json.loads(row['step'])!=['click',3-note['picked']] or parent['source']!=source['id']
                or json.loads(parent['step'])!=['back'] or not c.execute(
                    'select 1 from correction_release where id=? and released is not null',
                    (parent['id'],)).fetchone()):hold()
    if c.execute('update correction_release set released=? where id=? and released is null',
                 (now,row['id'])).rowcount!=1:hold()


def pending(c):
    """Keep earlier, ordinary browser work separate from this narrower correction contract."""
    return dict(c.execute("""select case when r.id is null then 'untracked'
                        when r.released is null then 'revocable' else 'in_flight' end, count(*)
                        from doing d left join correction_release r using(id)
                        where d.state='running' group by 1""").fetchall())


def recover(c):
    """Only an enrolled step with a durable unspent permit has proof of non-release."""
    if not c.in_transaction:raise RuntimeError('recovery needs a transaction')
    c.execute("""update doing set state='not done',note='worker ended before local release'
                 where state='running' and id in
                 (select id from correction_release where released is null)""")
    c.execute("""update doing set state='unknown',note='the program doing it ended'
                 where state='running'""")
