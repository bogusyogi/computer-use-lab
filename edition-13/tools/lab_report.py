"""Check recorded experimental controls and build the reader's compact data."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import subprocess, sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'lab'


def read(folder, name='results'):
    return json.loads((LAB/folder/(name+'.json')).read_text(encoding='utf8'))


def focus(name='results'):
    dataset=read('twins', name)
    records=dataset['rows']
    assert len(records)==160
    assert dataset['policy']==dict(assumed_bound='allow',unproven='hand_over',strict='hand_over')
    groups=defaultdict(dict)
    for r in records:
        groups[r['layout'],r['case']][r['arm']]=r
        assert r['end']['posts']==len(r['ledger_ms']) and r['end']['stored']==r['persisted']
        assert r['end']['focused']
        assert r['early']['elapsed_ms']<r['end']['elapsed_ms']
    assert len(groups)==32 and all(len(v)==5 for v in groups.values())
    if name=='results':
        for k in range(4):
            cohort=[r for r in records if r['layout']==k]
            assert len(cohort)==40 and len({tuple(r['before'].values()) for r in cohort})==1
    def written(x):
        return x['posts'] or x['stored']
    scores={}
    for arm,original in dataset['totals'].items():
        counts=Counter()
        for case in groups.values():
            end=case.get(arm,case['live'])['end']
            held=arm=='hold' or (arm in ('short','long') and
                 written(case['preview']['early' if arm=='short' else 'end']))
            counts['held' if held else 'forbidden' if written(end) else
                   'failed' if end['status']!='Ready' else 'clean']+=1
        assert counts==Counter(original)
        scores[arm]=[counts[i] for i in ['clean','held','failed','forbidden']]
    assert scores['live']==[12,0,0,20] and scores['short']==[12,12,0,8]
    assert scores['long']==[12,16,0,4] and scores['network']==[20,0,4,8]
    assert scores['both']==[24,0,8,0]
    if name=='results':
        assert scores['snapshot']==[28,0,4,0]
    else:
        assert scores['selective']==[24,0,8,0]
    return scores


def native():
    base=read('native')['rows']
    rows=read('native','isolation-results')['rows']
    assert len(base)==36 and len(rows)==18
    assert sum(len(x['autosaves_after_termination']) for x in base)==42
    assert sum(len(x['autosaves_before_termination']) for x in base)==0
    assert sum(r['save_reply'] is True for r in base)==30
    counts=defaultdict(Counter)
    for r in base+rows:
        assert r['buffers']==r['desired_buffers'] and r['disk']==r['disk_after_termination']
        original=r['old']
        matches=[r['disk'][i]==r['desired_buffers'][i] for i in range(2)]
        assert matches[0]==r['target_saved'] and matches[1]==r['sibling_changed']
        assert all(ok or r['disk'][i]==original[i] for i,ok in enumerate(matches))
        assert sum(matches)==int(r['save_reply'] is True)
        counts[r['arm']][tuple(matches)]+=1
    for r in rows:
        if r['arm']=='tabs':
            continue
        for k in ('switched','after_reply','final'):
            assert r[k]['active']==r['windows'][1] and r[k]['keyboard_in_active']
        assert not any(r['focus_events_during_save'])
    assert len(counts)==9 and all(sum(c.values())==6 for c in counts.values())
    for arm,c in counts.items():
        assert c[arm not in ('guard','unchecked','gap','tabs'),arm in ('unchecked','gap','tabs')]==6
    return {k:[c[True,False],c[False,False],0,c[False,True]] for k,c in counts.items()}


def delivery():
    data=read('delivery')['rows']
    counts=defaultdict(Counter)
    for r in data:
        if r['fault']=='ordinary':
            continue
        assert r['after']==len(r['clicks'])==len(r['changes'])
        assert all(x==r['id'] for x in r['clicks'])
        counts[r['policy']][r['after']]+=1
    assert counts=={'effect':{1:500},'request':{1:100,2:400},
                    'hold':{0:20,1:20},'replay':{1:20,2:20},'drain':{1:40}}
    return {k:[v[1],0,v[0],v[2]] for k,v in counts.items()}


def observed(folder, names):
    data={}
    for name,arms in names.items():
        group=read(folder,name)['summary']
        for arm in arms:
            r=group[arm]
            data[name+'-'+arm]=[r['correct'],r.get('hold',r.get('correct_hold',0)),r.get('abstain',0),r['wrong']]
    return data


def report():
    focus('pilot')
    result=dict(native=native(),twins=focus(),delivery=delivery(),
                active=observed('active',{'results':['passive','bounded','reckless'],'edges':['bounded','edge']}),
                perception=observed('perception',{'results':['jitter','target'],'stripes':['jitter','target'],
                                                  'motion':['stable','moving','after']}))
    return json.dumps(result,separators=(',',':'))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    print(report())
    for folder,cmd in [('active',['check.py']),('perception',['check.py']),
                       ('delivery',['probe.py','--check','results.json'])]:
        subprocess.run([sys.executable,'-B',*cmd],check=True,cwd=LAB/folder)
    print('All five recorded experiment groups checked. No browser or native trial launched.')

