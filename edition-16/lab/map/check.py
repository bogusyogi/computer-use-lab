"""Check recorded claims in this edition. No application launches."""
from collections import Counter
import json
from pathlib import Path
def get(name):return json.loads((Path(__file__).parent/(name+'.json')).read_text())
def counts(rows):return (len(rows),sum(r['correct'] for r in rows),sum(r['wrong'] for r in rows))
def main():
    assert __debug__
    n=get('native')
    assert len(n['shape'])==318 and n['summary']['matches']==[318]*6 and n['summary']['distinct_handles']==6
    assert [len(f) for f in n['scans']]==[0,1,1,0] and n['scans'][1]!=n['scans'][2]
    assert Counter(r['mode'] for r in n['rows'])=={'front':3,'behind':3,'minimized':3}
    assert all(r['saved'] and r['other_intact'] and r['mapped'] and r['same_active'] and
               r['active']==(r['mode']=='front') and r['hidden']==r['still_hidden']==(r['mode']=='minimized')
               and 'showing' in r['frame_state'] for r in n['rows'])
    a=get('actions')
    assert [len(a['snapshot'][k]) for k in ['APPLICATION','WINDOW']]==[35,67]
    assert len(a['turns'])==3
    for r in a['turns']:
        assert r['before']==r['reset'] and r['before']['flags']==r['changed']['flags']
        assert [k for k,v in r['before']['settings'].items() if v!=r['changed']['settings'][k]]==[r['key']]
    assert len(a['summary']['file_trials'])==3
    for t in a['summary']['file_trials']:
        assert t['saved'] and t['dirty'] and not (t['initial'] or t['after'])
    s=get('search')
    assert len(s['counts'])==249 and len(s['rows'])==48
    assert sum(c>1 for c in s['counts'].values())==15
    for k,(top,three) in dict(exact=(0,0),lexical=(5,6),dense=(1,5),blend=(4,6),expanded=(17,21),expanded_blend=(16,22)).items():
        group=[r for r in s['rows'] if r['family']=='paraphrase']
        assert sum(r['target'] in r['top'][k][:1] for r in group)==top
        assert sum(r['target'] in r['top'][k][:3] for r in group)==three
        assert all(r['top'][k][0]==r['target'] for r in s['rows'] if r['family']=='literal')
        assert all(bool(r['top'][k])==(k!='exact') for r in s['rows'] if r['family']=='hold')
    g=get('graph')
    base=g['maps']['base']
    assert (len(base['panels']),len(base['paths']),base['probe_count'],base['reads'])==(6,3,13,19)
    for kind,score in [('ordinal',(24,6,3)),('semantic',(24,9,3)),('pinned',(24,3,0)),('remap',(24,15,3))]:
        assert counts([r for r in g['trials'] if r['kind']==kind])==score
    assert counts(g['handoffs'])==(36,34,0)
    assert sum(len(t['calls']) for t in g['handoffs'])==105
    assert sum(any(c['epoch']==1 for c in t['calls']) for t in g['handoffs'])==35
    assert [sum(m['truth']==m['answer'] for m in g['models'][k]) for k in ['0','1']]==[18,17]
    for match,score in [(True,(12,12,0)),(False,(9,0,3))]:
        rs=[t['execution'] for t in get('rehearse') if (t['clone']==t['live'])==match and t['execution']]
        assert counts(rs)==score
    for key,score in [('expected_color',[18,24,6,48]),('received',[36,30,48,6])]:
        assert [sum(r[k]==r[key] for r in get('marker')) for k in ('structural','contained','hit','full_color')]==score
    ch=get('challenge')
    assert ch['minimal']==[['drift'],['extra']]
    for mode,wrong in [(False,12),(True,0)]:
        rs=[r for r in ch['rows'] if r['enforced']==mode]
        assert len(set(tuple(r['changes']) for r in rs))==32
        assert sum(r['commits']==['Lines'] for r in rs)==4 and sum(r['wrong'] for r in rs)==wrong
    print('PASS • window map, native commands, retrieval, learned routes, controllers, rehearsals, marker and mutations')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    main()

