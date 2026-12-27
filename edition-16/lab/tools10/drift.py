"""Replay contract drift. A surviving hint never carries a write grant."""
from pathlib import Path
import json,copy
from compiler10 import generate,inventory
ROOT=Path(__file__).parent
def load(name):return json.loads((ROOT/name).read_text())
def compare(old,new):
    result={}
    rows=inventory(new)
    for name,record in generate(old).items():
        previous=record['source']
        found=[r for r in rows if r['key']==previous['key']]
        if len(found)!=1:
            status='collision' if found else 'gone'
        elif any(found[0][k]!=previous[k] for k in ('parameter','state','group','verb')):
            status='type_change'
        else:status='retain_hint'
        result[name]=dict(structure=status,grant=False)
    return result
def run():
    source=load('../map/actions.json')['snapshot']
    records=[]
    for mode in ['reorder','enabled','parameter','state','scope','remove','duplicate','hidden_effect']:
        new=copy.deepcopy(source)
        ls=new['WINDOW']
        save=next(x for x in ls if x['action']=='file.save')
        if mode=='reorder':ls.reverse()
        if mode=='enabled':save['enabled']=not save['enabled']
        if mode=='parameter':save['parameter']='s'
        if mode=='state':save['state']='b'
        if mode=='scope':new['APPLICATION'].append(save)
        if mode in ('scope','remove'):ls.remove(save)
        if mode=='duplicate':ls.append(save.copy())
        # Hidden effect has no descriptor change by construction.
        result=compare(source,new)
        records.append(dict(change=mode,decisions=result,retained=sum(r['structure']=='retain_hint' for r in result.values())))
    obs=load('observe.json')
    trials=[]
    for name,truth in obs['summary'].items():
        samples=[set(r['events']) & set(r['changes']) for r in obs['rows'] if r['label']==name]
        for condition in ['clean','intermittent','coupled','unrelated_only']:
            decoy='unrelated'
            s=[x.copy() for x in samples]
            if condition=='intermittent':s[0].add(decoy)
            if condition=='coupled':
                for x in s:x.add(decoy)
            if condition=='unrelated_only':s=[{decoy} for x in s]
            matches=set.intersection(*s)
            trials.append(dict(menu=name,scenario=condition,matches=sorted(matches),truth=truth,
                verdict='ambiguous' if len(matches)!=1 else 'candidate' if truth in matches else 'wrong'))
    return dict(versions=records,correlation=trials)
if __name__=='__main__':
    Path('drift.json').write_text(json.dumps(run(),indent=2))

