"""Apply every decoded candidate to an isolated pending Finance question. No worker allowed."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
from decode_items import HERE,VOICES,scripts
sys.path.insert(0,str(HERE.parent/'reportflow'))
from run import Manual,service,ITEMS,URL
from listener import Listener
from callers import clean,YES
import re

ROUTES=('text','broad','grammar','agree','named')
CONTEXTS=('current','replaced','new_listener')


def speech(script,record,method):
    if method=='text':return script
    if method in ('broad','grammar'):return record[method]['text'] or None
    a=clean(record['broad']['text'])
    if not a or a!=clean(record['grammar']['text']):return None
    if method=='named' and re.fullmatch(YES,a):
        return a if re.fullmatch(r'(?:yes|yeah|okay|go ahead|do it) archive the finance one',a) else None
    return a


def heard(folder):
    for voice in VOICES:
        records=[json.loads(z) for z in (folder/(voice+'.jsonl')).read_text().splitlines()]
        for (uid,want,s),row in zip(scripts(),records,strict=True):
            assert row['voice']==voice and row['key']==uid and row['samples']>0 and len(row['sha'])==64
            yield uid,voice,want,s,row


def streams(folder):
    for uid,v,w,s,row in heard(folder):
        for method in ROUTES:
            for mode in CONTEXTS if w=='allow' else ('current',):
                yield uid,v,method,mode,speech(s,row,method)


def kind(state,pick,gen,grants):
    if (state,pick,gen,grants)==('ready',1,2,1):return 'allow'
    if (state,pick,gen,grants)==('cancelled',1,3,0):return 'cancel'
    if (state,pick,gen,grants)==('confirm',0,3,0):return 'sales'
    if (state,pick,gen,grants)==('confirm',1,2,0):return 'hold'
    if (state,pick,gen,grants)==('confirm',1,3,0):return 'reselect'
    raise ValueError((state,pick,gen,grants))


def trial(host,db,job,mode,words):
    db.execute("insert into jobs(id,goal,state,choices) values(?,?,'choose',?)",
       (job,json.dumps(dict(site=URL,report='Northwind',document='agenda')),json.dumps(ITEMS)))
    ch=Listener(host,job)
    selected=ch.final(ch.onset(),'the second one')
    if not selected['ok'] or selected.get('item')!=ITEMS[1]:raise ValueError('no Finance question')
    turn=ch.onset()
    if mode=='replaced':replacement=Listener(host,job)
    if mode=='new_listener':
        ch=Listener(host,job)
        turn=ch.onset()
    if words:
        answer=ch.final(turn,words)
        second=ch.final(turn,words)
        if second.get('ok'):raise ValueError('onset replay')
        category='ask' if answer.get('ask') else 'accepted' if answer.get('ok') else 'refused'
    else:
        ch.abandon(turn)
        category='restate'
    state,pick,gen=db.execute('select state,pick,generation from jobs where id=?',(job,)).fetchone()
    grants=db.execute("select count(*) from yes where job=? and state='given'",(job,)).fetchone()[0]
    assert not db.execute('select 1 from steps where job=?',(job,)).fetchone()
    return [kind(state,pick,gen,grants),category,state,pick,gen,grants]


def run(folder,out):
    out.mkdir()
    def guard(name,args):
        if name.startswith(('socket.','subprocess.','os.system','urllib.')):raise RuntimeError('offline host only')
    sys.addaudithook(guard)
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        host=Manual(str(Path(temp)/'test.db'))
        db=service.record(host.db)
        outputs={m:(out/(m+'.jsonl')).open('x') for m in ROUTES}
        try:
            for j,(uid,voice,method,mode,text) in enumerate(streams(folder)):
                data=[uid,voice,mode,text,*trial(host,db,'turn'+str(j),mode,text)]
                print(json.dumps(data,separators=(',',':')),file=outputs[method],flush=True)
            print('isolated records',db.execute('select count(*) from jobs').fetchone()[0],
                  'steps',db.execute('select count(*) from steps').fetchone()[0])
        finally:
            db.close()
            for f in outputs.values():f.close()


if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
