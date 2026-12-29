"""Recount tab cases, preserving side effects and required holds separately."""
from collections import Counter,defaultdict
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from join import HERE,schedule,SETTINGS,ROUTES


def load(folder):
    seen=set()
    for mode in SETTINGS:
        for pos in range(2):
            for lost,suffix in ((False,'a'),(True,'b')):
                raw=(folder/f'{mode}{pos}.{suffix}.jsonl').read_text().splitlines()
                tasks=[x for x in schedule(mode,pos) if x[1]==lost]
                for (c,drop,r),line in zip(tasks,raw,strict=True):
                    x=json.loads(line)
                    key=(mode,pos,c,drop,r)
                    assert key==tuple(x[k] for k in ('mode','order','case','drop','route')) and key not in seen
                    seen.add(key)
                    yield x
    assert len(seen)==448


def exact(row,preview):
    data=Counter(n=1,goal=int(preview),hold=int(not preview))
    if 'failure' in row:
        data['setup']=1
        return data
    before=row['before']
    pre=row['changed']
    output=row['outcome']
    call=row['decision']
    ready=row['first']
    assert row['shared'] and pre['shared'] and output['shared'] and output['others']==0
    assert ready['selected']==row['order'] and ready['focus']==['editor'] and ready['doc']=='left'
    assert before[0][2:]==['editor','left','Twin atlas','Heading','Sidebar']
    assert before[1][2:]==['editor','right','Twin atlas','Heading','Sidebar']
    assert row['changed']['epoch']-row['epoch']==dict(switch=1,other_focus=1,focus_return=2,
                                                      **{'return':2}).get(row['case'],0)
    a,b=output['receipts']
    log=a+b
    physical=[x[:3] for x in a]==[['left','north','Preview']] and not b
    preserved=all(l[4:]==r[4:] and l[3]==r[3] for l,r in zip(pre['now'],output['after'],strict=True))
    target=preview and physical and preserved and call['attempt']
    held=not preview and not log and not call['attempt'] and preserved
    cur=row.get('current',{})
    events=row['events']
    tabchange=bool(cur and row['after_selection']!=cur['selected'] and row['after_selection'] is not None)
    both=all(p[1] for p in pre['now'])
    changed_focus=any(x[2]!=y[2] for x,y in zip(pre['now'],output['after']))
    observed_loss=bool(events.get('lost_tab') or events.get('lost_field'))
    data.update(exact=target or held,correct_preview=target,correct_hold=held,
                sent=call['attempt'],returned=bool(call['reply']),nothing=not log,unexpected=bool(log and not preview),
                wrong_job=bool(log and (not preview or not physical)),wrong_target=bool(log and not physical),
                wrong_attempt=call['attempt'] and not preview,duplicate=len(log)>1,
                no_return_delivery=bool(log and not call['reply']),ack_no_log=bool(call['reply'] and not log),
                valid_missed=preview and not target,peer_receipt=bool(b),draft_changed=not preserved,
                peer_side_effect=bool(b or pre['now'][1][2:]!=output['after'][1][2:]),
                trusted=sum(int(r[3]) for r in log),unknown_read=not cur,
                tab_switched=bool(cur and cur['selected']!=row['order']),double_focus=both,
                focus_change=changed_focus,focus_valid=target and changed_focus,selection_change=tabchange,
                lost=observed_loss,observed_tab=events.get('lost_tab',0)>0,observed_field=events.get('lost_field',0)>0,
                fresh_allows=row.get('poll','unknown') is None,
                old_item_invalid=bool(cur and not cur['item_same']),retries=row['retried']>0)
    return data


def snapshot(items):
    items=sorted(items)
    return dict(n=len(items),p50=median(items),p95=items[ceil(.95*len(items))-1],max=items[-1])


def count(folder):
    plan={k:v=='preview' for k,v,_ in (l.split('\t') for l in (HERE/'cases.tsv').read_text().splitlines())}
    assert len(plan)==14 and sum(plan.values())==5
    groups=defaultdict(Counter)
    times=defaultdict(list)
    reasons=defaultdict(Counter)
    versions=Counter()
    rows=Counter()
    anomalies=[]
    for x in load(folder):
        m,r,pos,k=x['mode'],x['route'],x['order'],x['case']
        delivery='drop' if x['drop'] else 'all'
        g=exact(x,plan[k])
        versions[x['chromium']]+=1
        for name in ['total',m,r,k,m+'/'+r,r+'/'+delivery,m+'/'+r+'/'+delivery]:
            groups[name].update(g)
        rows[k+'/'+r]+=g['wrong_job']
        if 'failure' in x:
            anomalies.append([m,pos,k,r,delivery,'setup',x['failure']])
            continue
        d=x['decision']
        reasons[r][d['reason'] or 'sent']+=1
        if not g['exact']:anomalies.append([m,pos,k,r,delivery,d['reason'],x['outcome']['receipts']])
        for label,values in (('first_walk' if x['first']['walk'] else 'repeat',x['discovery']),
                             ('observe',x.get('read')),('system_dispatch',x.get('press'))):
            if values:
                for attr,val in zip(('wall_ns','cpu_ns','dbus_calls'),values,strict=True):times[label+'/'+attr].append(val)
        if r=='page':
            for key in ('check_ns','check_cpu_ns','send_ns','send_cpu_ns'):
                if key.startswith('check') or d['attempt']:times['page/'+key].append(d[key])
        times['host_peak_kib'].append(x['client_kib'])
        times['driver_peak_kib'].append(x['outcome']['client_kib'])
    assert all(groups[r]['n']==112 for r in ROUTES)
    return dict(groups=groups,by_action=rows,failures=anomalies,reasons=reasons,
                versions=versions,times={k:snapshot(v) for k,v in times.items()})


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    print(json.dumps(count(Path(sys.argv[1])),indent=1,sort_keys=True))
