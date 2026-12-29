"""After the initial experiment. Reopen the same pages. No output-driven changes to the rule."""
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import platform
import random
from time import monotonic_ns
from score import grade

ROOT=Path(__file__).resolve().parent


def specs():
    return json.loads((ROOT/'manifest.json').read_text())


def sample(browser,s,prior):
    from run import deck,GOALS,line,Surface,solve
    app,b,op=s['app'],s['build'],s['op']
    order,home=deck(app,b)
    request=dict(app=app,build=b,op=op,owner='North',want=GOALS.get(op),capture=s['capture'])
    hint=prior['practice'][op]
    row=dict(unit=s['id'],arm='full',policy='retained',hint=hint)
    start=monotonic_ns()
    client=None
    try:
        with browser.new_context(service_workers='block',viewport={'width':900,'height':670},device_scale_factor=1) as c:
            client=Surface(c,dict(names=order,home=home,op=op,alt=s['variant'],clip=s['clip']))
            before=client.grade()
            row['initial']=sha256(line([s['id'],before,home,s['clip'],client.proof()]).encode()).hexdigest()
            try:
                row['result'],row['answer']=solve(request,client,hint,prior['rule'],len(order))
            finally:
                row.update(client.t)
                row['after']=client.grade()
                row['effects']=client.proof()
    except Exception as exc:row.update(error=type(exc).__name__,result='error',answer=None)
    finally:
        if client:client.db.close()
    row['elapsed_us']=(monotonic_ns()-start)//1000
    return row


def run(directory,chromium):
    from run import sync_playwright,line,packages
    prior=json.loads((ROOT/'practice.json').read_text())
    rows=specs()
    random.Random(875204).shuffle(rows)
    directory.mkdir()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=chromium,headless=True,chromium_sandbox=True)
        (directory/'meta.json').write_text(line(dict(browser=b.version,python=platform.python_version(),
                                                      playwright=packages.version('playwright'),units=len(rows)))+'\n')
        for i,s in enumerate(rows):
            receipt=sample(b,s,prior[s['app']])
            with (directory/('card%02d.jsonl'%s['card'])).open('a') as f:print(line(receipt),file=f)
            if 'error' in receipt or (i+1)%40==0:print(i+1,receipt.get('error','complete'),flush=True)
        b.close()


def load(directory,arm):
    rows=[json.loads(u) for f in sorted(directory.glob('card*.jsonl')) for u in f.read_text().splitlines()]
    subset=[r for r in rows if r['arm']==arm]
    data={r['unit']:r for r in subset}
    assert len(subset)==len(data)==176
    return data


def check(directory):
    new=load(directory,'full')
    baselines={a:load(ROOT/'raw',a) for a in ('cold','learned','qualified','full')}
    counts={k:Counter() for k in ('all','1','2')}
    compare={a:Counter() for a in baselines}
    policies={k:Counter() for k in ('full','retain','discard','reindex')}
    prior=json.loads((ROOT/'practice.json').read_text())
    history=Counter()
    for task in specs():
        k=task['id']
        row=new[k]
        assert row['policy']=='retained' and row['hint']==prior[task['app']]['practice'][task['op']]
        c=grade(task,row)
        counts['all'].update(c)
        counts[str(task['build'])].update(c)
        if 'error' in row:continue
        for a,rows in baselines.items():
            old=rows[k]
            assert old['initial']==row['initial']
            d=grade(task,old)
            for measure in ('success','specific_hold'):
                gap=c[measure]-d[measure]
                compare[a][measure+'_gains']+=int(gap>0)
                compare[a][measure+'_losses']+=int(gap<0)
            delta=c['reads']-d['reads']
            compare[a]['read_delta']+=delta
            compare[a]['over_one']+=int(delta>1)
        # The last section on the complete cold path is known from the first trial.
        cold=baselines['full'][k]['inspect']
        order=row['after']['order']
        pos=order.index(cold[-1])
        assert cold==order[:pos+1] and row['inspect'][-1]==cold[-1]
        retained=[row['hint']]+[key for key in order if key!=row['hint']]
        assert retained[:retained.index(cold[-1])+1]==row['inspect']
        key=(task['app'],task['build'],task['op'])
        nth=history[key]+1
        history[key]+=1
        for name,reads in dict(full=len(cold),retain=len(row['inspect']),
                               discard=len(cold) if task['build']==2 else len(row['inspect']),reindex=1).items():
            policies[name]['repeat_'+str(nth)]+=reads
            policies[name]['build'+str(task['build'])]+=reads
            policies[name]['request_reads']+=reads
    setup=sum(len(a['setup_sections']) for a in prior.values())
    for name,r in policies.items():
        r['setup']={'full':0,'retain':setup,'discard':setup,'reindex':2*setup}[name]
        r['including_setup']=r['request_reads']+r['setup']
    passed=(all(counts['all'][k]==0 for k in ('wrong_effect','wrong_answer','approval_fault','privacy','errors'))
            and all(v['success_losses']==v['specific_hold_losses']==0 for v in compare.values())
            and compare['full']['over_one']==0)
    return dict(counts=counts,compare=compare,read_projection=policies,passes=passed)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--chromium',default='/usr/bin/chromium')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    if a.check:print(json.dumps(check(a.out),indent=1,sort_keys=True))
    else:run(a.out,a.chromium)
