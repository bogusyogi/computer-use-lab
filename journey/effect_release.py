"""Last host decisions before a validated browser request or document adapter call.

A grant is spent on reservation. Each prepared row can release only once. Missing
or stale release evidence never makes a previous grant available again.
"""
import json
import time
from archive_receipt import identifier
from dispatch import digest
import note_authority


TABLE="""create table if not exists report_release(
 job text not null,name text not null,generation integer not null,epoch integer not null,
 binding text not null,base text not null,review text,until real not null,
 state text not null,primary key(job,name));"""


def authority(c,job,name,binding):
    original=note_authority.issued(c,job,binding)
    if not original:return None
    if name=='archive':return None,original['until']
    if name!='save':return None
    if not c.execute("""select 1 from archive_proof p join steps s on p.job=s.job
                        where p.job=? and p.operation=? and s.name='archive' and s.state='proven'""",
                     (job['id'],identifier(binding))).fetchone():return None
    if not c.execute('select 1 from note_review where job=?',(job['id'],)).fetchone():
        return None,original['until']
    review=note_authority.review(c,job,binding)
    if not review or review['state']!='used' or not review['challenge']:return None
    return review['challenge'],review['until']


def prepare(c,job,name,binding):
    if not c.in_transaction:raise RuntimeError('prepare inside the admission transaction')
    grant=authority(c,job,name,binding)
    if not grant:raise RuntimeError('missing original admission')
    c.execute("insert into report_release values(?,?,?,?,?,?,?,?,'prepared')",
              (job['id'],name,job['generation'],job['epoch'],binding,job['base'],*grant))


def check(c,owner,name,binding,consume):
    """Run in a host write transaction. Only a literal True may release a delivery."""
    if not c.in_transaction:raise RuntimeError('release outside transaction')
    if type(consume) is not bool or name not in ('archive','save'):return False
    key=(owner['id'],name)
    record=c.execute("select * from report_release where job=? and name=? and state='prepared'",key).fetchone()
    if not record or record['binding']!=binding:return False
    current=c.execute("select * from jobs where id=? and state='ready'",key[:1]).fetchone()
    if not current:return False
    if any(current[k]!=owner[k] for k in ('generation','epoch','base','pick','choices','goal')):return False
    if any(record[k]!=owner[k] for k in ('generation','epoch','base')):return False
    if not c.execute("select 1 from steps where job=? and name=? and state='sent'",key).fetchone():return False
    choices=json.loads(current['choices'] or '[]')
    pick=current['pick']
    if not isinstance(choices,list) or type(pick) is not int or not 0<=pick<len(choices):return False
    goal=json.loads(current['goal'])
    if digest(current,choices[pick],goal['document'])!=binding:return False
    if authority(c,current,name,binding)!=(record['review'],record['until']):return False
    if not record['until']>time.time():return False
    if not consume:return True
    return c.execute("""update report_release set state='released' where job=? and name=?
                        and state='prepared'""",key).rowcount==1


def can_withdraw(c,j):
    """Never promise to recall something the adapter may already have received."""
    if j['state']!='ready':return False
    states=dict(c.execute("select name,state from report_release where job=?",(j['id'],)))
    if states.get('save')=='prepared':return True
    if states.get('archive') not in ('prepared','released'):return False
    return not c.execute("select 1 from steps where job=? and name='save'",(j['id'],)).fetchone()


def stop(c,job):
    """Only a prepared obligation with an unissued release can be definitively held."""
    for name,held in [('archive','not sent'),('save','not done')]:
        if c.execute("""update report_release set state='revoked'
                        where job=? and name=? and state='prepared'""",(job,name)).rowcount:
            c.execute("""update steps set state=?,note='withdrawn before host release'
                         where job=? and name=? and state='sent'""",(held,job,name))


def seal(c,owner,name,binding):
    """Retire one previous epoch's unused handoff. Never infer from a missing row."""
    if not c.in_transaction:raise RuntimeError('fence the old worker in a transaction')
    if name not in ('archive','save'):return False
    job=c.execute("select * from jobs where id=? and state='ready'",(owner['id'],)).fetchone()
    if not job or any(job[k]!=owner[k] for k in ('epoch','generation','base','goal','pick','choices')):
        return False
    key=(job['id'],name)
    row=c.execute("""select * from report_release where job=? and name=?
                     and state='prepared' and epoch<?""",(*key,job['epoch'])).fetchone()
    if not row or row['binding']!=binding or row['generation']!=job['generation'] or row['base']!=job['base']:
        return False
    pick=job['pick']
    choices=json.loads(job['choices'] or '[]')
    if type(pick) is not int or not 0<=pick<len(choices):return False
    if digest(job,choices[pick],json.loads(job['goal'])['document'])!=binding:return False
    if authority(c,job,name,binding)!=(row['review'],row['until']):return False
    if not c.execute("select 1 from steps where job=? and name=? and state='sent'",key).fetchone():return False
    c.execute("update report_release set state='sealed' where job=? and name=?",key)
    held='not sent' if name=='archive' else 'not done'
    c.execute("update steps set state=?,note='the earlier worker never released this delivery' where job=? and name=?",
              (held,*key))
    return True
