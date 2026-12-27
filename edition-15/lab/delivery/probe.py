"""Isolated Chromium delivery lab. No network, physical desktop or screenshot API.

Run from lab/delivery using python3 -B probe.py --output new-results.json.
The local harness owns only its private page, worker pair and SQLite scratch DB.
"""
import argparse
from collections import Counter
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile
import time

FAULTS = ("lost_reply", "new_request", "worker_crash", "delayed_commit", "reservation_race")
POLICIES = ("effect", "request")
SPLIT = ("before", "after")
RECOVERY = ("replay", "hold", "drain")
DEADLINE_MS = 10

# One mutable authorization record per key. Worker owns admission. The
# controller is a separate input broker and independently observes the result.
def worker(dbfile):
    db = sqlite3.connect(dbfile, isolation_level=None)
    db.execute("pragma synchronous=FULL")
    def emit(*fields):
        print(json.dumps(fields), flush=True)
    for line in sys.stdin:
        action, key, target, request = json.loads(line)
        if action == 'lookup':
            emit('state',db.execute('select state from journal where k=?',(key,)).fetchone()[0])
            continue
        if action == 'release':
            changed = db.execute("update journal set state='released' where k=? and state='reserved'",(key,)).rowcount
            emit('released',changed)
            continue
        if action == 'settle':
            changed = db.execute("update journal set state='consumed' where k=? and state='reserved'",(key,)).rowcount
            emit('settled',changed)
            continue
        assert action == 'try'
        # Every insertion and any reuse after a confirmed release are atomic.
        db.execute("begin immediate")
        row = db.execute('select target,state from journal where k=?',(key,)).fetchone()
        if row and row[0] != target:
            raise ValueError('wrong_target')
        if row is None:
            db.execute("insert into journal values (?,?,?,'reserved')",(key,target,request))
        elif row[1] == 'released':
            db.execute("update journal set state='reserved',request=? where k=?",(request,key))
        db.execute("commit")
        if row and row[1] != 'released':
            emit('blocked',row[1])
            continue
        emit('reserved',target)
        # Two injection points: before the input request and after it crosses
        # the driver boundary, before settlement. SIGKILL bypasses cleanup.
        if not sys.stdin.readline():
            return
        emit('click',target)
        verdict=json.loads(sys.stdin.readline())
        if not verdict:
            return
        if verdict == 'observed':
            db.execute("update journal set state='consumed' where k=?",(key,))
        emit('reply',verdict)


class Worker:
    def __init__(self, dbfile):
        self.dbfile=dbfile
        self.start()

    def start(self):
        self.p=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'--worker',self.dbfile],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)

    def exchange(self,message):
        self.p.stdin.write(json.dumps(message)+'\n')
        self.p.stdin.flush()
        line=self.p.stdout.readline()
        if not line:
            raise RuntimeError('worker_closed')
        return json.loads(line)

    def retire(self, abrupt=False):
        if abrupt:
            self.p.kill()
        self.p.stdin.close()
        code=self.p.wait(timeout=10)
        self.p.stdout.close()
        if abrupt:
            if code != -9:
                raise RuntimeError('expected Linux SIGKILL')
        elif code != 0:
            raise RuntimeError('unexpected_exit')


APP="""<!doctype html><meta charset=utf-8>
<style>body{margin:0}button{width:180px;height:70px}</style>
<button id="inc">Increment</button><output id="n">0</output>
<script>
const control=document.querySelector('button'), counter=document.querySelector('output');
let queue=[], hold=false;
function initialize(id,delayed){
 if(queue.length) throw Error('undrained target');
 control.dataset.id=id;counter.firstChild.data='0';hold=delayed;
}
function apply(id){
 if(control.dataset.id!==id) throw Error('late target');
 counter.firstChild.data=String(Number(counter.textContent)+1);
}
control.addEventListener('click', () => {
 const id=control.dataset.id;
 if(hold) queue.push(id);else apply(id);
});
// The fixture's special contract: synchronous drain of every pending write.
// No network, other writer, background timer or callback can mutate after this.
function drain(){
 hold=false;
 const previous=queue;queue=[];
 for(const id of previous) apply(id);
 return counter.textContent;
}
</script>"""

# The input and DOM observers record events independently of the app handler
# and policy. They are in the same trusted browser fixture, not another machine.
OBSERVER="""() => {
 let key='',trusted=true,dispatches=[],changes=[];
 document.addEventListener('click',e=>{
   trusted=trusted&&e.isTrusted;dispatches.push(e.target.dataset.id);
 },true);
 const output=document.querySelector('output');
 const m=new MutationObserver(records=>{
   for(const r of records) changes.push([document.querySelector('button').dataset.id,Number(r.oldValue)]);
 });
 m.observe(output,{characterData:true,characterDataOldValue:true,subtree:true});
 window.startTrace=(id)=>{key=id; m.takeRecords();trusted=true;dispatches=[];changes=[];return +output.textContent};
 window.observeTrace=()=>({key,trusted,dispatches,changes,after:+output.textContent});
}"""


def trial(page, workers, db, target, fault, policy):
    first, rival=workers
    split=fault in SPLIT
    delayed=fault in ('delayed_commit','before','after')
    before=page.evaluate('([id,delay])=>{initialize(id,delay);return startTrace(id)}',[target,delayed])
    timeline=[]
    rpc=[]
    def value():
        return page.evaluate("()=>+document.querySelector('output').textContent")
    def key(req):
        return target+'-'+req if policy in ('request','replay') else target
    def msg(w,action,req='A'):
        return w.exchange([action,key(req),target,req])
    def reserve(w,req):
        answer=msg(w,'try',req)
        timeline.append([req,answer[0],answer[1] if answer[0]=='blocked' else None])
        return answer[0]=='reserved'
    def click(w,req):
        if w.exchange("continue")!=['click',target]:
            raise ValueError('wrong_request')
        rpc.append(req)
        page.mouse.click(80,30)
        timeline.append([req,'input'])
    def answer(w,req,verdict):
        if w.exchange(verdict)!=['reply',verdict]:
            raise ValueError('missing_reply')
        timeline.append([req,verdict])
    def drop():
        # The worker has settled. The injector consumes the completed reply,
        # closes the stream and reconnects. No reply reaches the retry client.
        first.retire()
        first.start()
        timeline.append(['drop_reply','reconnect'])
    def kill():
        first.retire(abrupt=True)
        first.start()
        status=msg(first,'lookup')
        if status!=['state','reserved']:
            raise ValueError('undurable_reservation')
        timeline.append(['SIGKILL',status[1]])
    def drain():
        count=int(page.evaluate('()=>drain()'))
        timeline.append(['drain',count])
        return count
    def challenge(w,req):
        if reserve(w,req):
            click(w,req)
            answer(w,req,'observed' if value()>0 else 'pending')

    if before!=0 or not reserve(first,'A'):
        raise ValueError('fixture_reset')
    if fault=='reservation_race':
        challenge(rival,'B')
        click(first,'A')
        answer(first,'A','observed' if value()>0 else 'pending')
    else:
        if fault!='before':
            click(first,'A')
        if fault in ('before','after','worker_crash'):
            kill()
        elif fault=='delayed_commit':
            start=time.monotonic_ns()
            time.sleep(DEADLINE_MS/1000)
            elapsed=(time.monotonic_ns()-start)//1_000_000
            if value()!=0 or elapsed<DEADLINE_MS:
                raise ValueError('failed_to_delay')
            timeline.append(['deadline_ms',elapsed])
            answer(first,'A','pending')
        elif fault in ('lost_reply','new_request','ordinary'):
            if value()!=1:
                raise ValueError('ordinary_commit_failed')
            answer(first,'A','observed')
            if fault!='ordinary':
                drop()
        else:
            raise ValueError('unknown_fault')
        observed=value()
        if observed != (0 if delayed else 1):
            raise ValueError('incorrect_injection')
        timeline.append(['visible_before_retry',observed])
        if split and policy=='drain':
            after=drain()
            if after==0:
                if msg(first,'release')!=['released',1]:
                    raise ValueError('unsafe_release')
                timeline.append(['proved_absent'])
        if fault!='ordinary':
            challenge(rival if fault=='delayed_commit' else first,
                      'A' if fault=='lost_reply' else 'B')

    # The auditor observes the actual outcome only after the policy has acted.
    # For drain recovery above, the policy can also invoke the trusted barrier.
    final=drain()
    external=page.evaluate('()=>observeTrace()')
    if external['key']!=target or not external['trusted']:
        raise ValueError('untrusted_target')
    dispatches=external['dispatches']
    changes=external['changes']
    complete=(len(rpc)==len(dispatches) and all(x==target for x in dispatches)
              and changes==[[target,k] for k in range(final)] and external['after']==final)
    # Consume a remaining reservation only with exactly one confirmed effect
    # and one exclusive key. A duplicate is a fault, never a successful repair.
    pending=db.execute("select k from journal where target=? and state='reserved'",(target,)).fetchall()
    if final==1 and pending==[(key('A'),)] and complete and policy not in ('request','replay'):
        if msg(first,'settle')!=['settled',1]:
            raise ValueError('reconciliation_failed')
    balances=db.execute("select request,state from journal where target=? order by request",(target,)).fetchall()
    return dict(id=target,policy=policy,fault=fault,rpc=rpc,clicks=dispatches,changes=changes,
                before=before,after=final,complete=complete,journal=balances,events=timeline)



def schedule(n,pairs):
    yield 'setup','ordinary','effect'
    seq=0
    for reps, faults, policies in ((n,FAULTS,POLICIES),(pairs,SPLIT,RECOVERY)):
        for i in range(reps):
            for fault in faults:
                for policy in policies[i%len(policies):]+policies[:i%len(policies)]:
                    seq+=1
                    yield f't{seq:04d}',fault,policy


def run(args):
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(dir=args.output.parent) as folder, sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path=args.chromium,
            args=['--disable-dev-shm-usage','--disable-background-networking'])
        ctx=browser.new_context(offline=True,viewport={"width":400,"height":200})
        page=ctx.new_page()
        page.set_content(APP)
        page.evaluate(OBSERVER)
        path=os.path.join(folder,'journal.sqlite')
        db=sqlite3.connect(path,isolation_level=None)
        mode=db.execute('pragma journal_mode=WAL').fetchone()[0]
        if mode!='wal':
            raise ValueError('missing_wal')
        db.execute("create table journal(k text primary key,target text,request text,state text)")
        db.execute("create index by_target on journal(target)")
        manifest=dict(platform=platform.platform(),python=platform.python_version(),
                      playwright=importlib.metadata.version('playwright'),chromium=browser.version,
                      sqlite=sqlite3.sqlite_version,deadline_ms=DEADLINE_MS,
                      repetitions=args.repetitions,pairs=args.pairs,scope='browser pilot')
        workers=[Worker(path),Worker(path)]
        try:
            with args.output.open('x') as out:
                out.write('{"manifest":'+json.dumps(manifest)+',"rows":[\n')
                for target,fault,policy in schedule(args.repetitions,args.pairs):
                    if target!='setup':
                        out.write(',\n')
                    rec=trial(page,workers,db,target,fault,policy)
                    out.write(json.dumps(rec,separators=(',',':')))
                    out.flush()
                    if target=='setup' and (not rec['complete'] or rec['after']!=1):
                        raise ValueError('setup_failed')
                out.write('\n]}\n')
        finally:
            for w in workers:
                w.retire()
            db.close()
            browser.close()


def check(path):
    data=json.loads(path.read_text())
    meta=data['manifest']
    print(meta)
    counts={}
    expected=list(schedule(meta['repetitions'],meta['pairs']))
    if len(expected)!=len(data['rows']):
        raise ValueError('incomplete')
    for row,(target,fault,policy) in zip(data['rows'],expected):
        n=row['after']
        if (row['id'],row['fault'],row['policy'])!=(target,fault,policy):
            raise ValueError('schedule')
        if (not row['complete'] or row['before']!=0 or row['clicks']!=[target]*n
            or row['changes']!=[[target,k] for k in range(n)]
            or row['rpc']!=[ev[0] for ev in row['events'] if len(ev)>1 and ev[1]=='input']
            or len(row['rpc'])!=n):
            raise ValueError('observation '+target)
        if policy in ('effect','drain') and (n!=1 or row['journal']!=[[row['rpc'][0],'consumed']]):
            raise ValueError('effect_or_reconciliation '+target)
        if fault in SPLIT and (['SIGKILL','reserved'] not in row['events'] or ['visible_before_retry',0] not in row['events']):
            raise ValueError('not_matched '+target)
        counts.setdefault((fault,policy),Counter())[n]+=1
    for group,values in sorted(counts.items()):
        print(*group,dict(values))


def main():
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output',type=Path)
    mode.add_argument('--check',type=Path)
    parser.add_argument('--chromium',default='/usr/bin/chromium')
    parser.add_argument('--repetitions',type=int,default=100)
    parser.add_argument('--pairs',type=int,default=20)
    args=parser.parse_args()
    if args.check:
        return check(args.check)
    if args.repetitions<1 or args.pairs<1:
        parser.error('positive repetitions required')
    run(args)
    check(args.output)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--worker':
        worker(sys.argv[2])
    else:
        main()
