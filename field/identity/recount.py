"""Audit pre-existing records only. Keep the cohort and arm of every result."""
from pathlib import Path
import json,hashlib,statistics,re
from collections import Counter,defaultdict

root=Path(__file__).resolve().parents[2]
files={}
def load(path):
    b=(root/path).read_bytes()
    files[path]=hashlib.sha256(b).hexdigest()
    return json.loads(b)

tabs={}
for cohort in ('intel','apple-m6-macos27'):
    rows=load('results/final/tabs/'+cohort+'.json')['rows']
    by=defaultdict(Counter)
    for r in rows:
        match=re.fullmatch(r'a=(.*?) b=(.*?) shows=(.*) sheets=(\d+)',r['note'])
        assert match
        a,b,shown,num=match.groups()
        result='wrong_document' if b!='two' else 'saved' if a=='draft a' else 'nothing'
        assert result==r['result']
        by[r['arm']+'/'+r['when']][result]+=1
    tabs[cohort]=by
front={}
for cohort in ('mac','windows'):
    rows=load('results/final/front/'+cohort+'.json')['rows']
    by=defaultdict(list)
    for r in rows:
        m=re.match(r'away_ms ([\d.]+) samples (\d+) returns (\d+)',r['note'])
        assert m
        by[r['variant']].append((r['result'],float(m[1]),int(m[2])))
    front[cohort]={k:dict(results=Counter(t[0] for t in v),median_away_ms=statistics.median(t[1] for t in v),
                          min_samples=min(t[2] for t in v)) for k,v in by.items()}
narrow={}
for platform in ('macos-15-intel','windows-2022'):
    rows=load('results/final/narrow/lean-'+platform+'-target.json')['rows']
    by=defaultdict(Counter)
    for r in rows:
        by[r['case']][r['result']]+=1
        if r['case'].startswith('rows_'):
            assert (r['log'],r['result']) in [(['open Row 0004'],'once'),([],'nothing')]
    narrow[platform]=by
exposure={}
for platform,short in (('mac','mac'),('windows','win')):
    by=defaultdict(Counter)
    for r in load('results/final/mapstudy/'+platform+'/'+short+'-exposure.json')['rows']:
        by[str(r['switch'])].update(dict(n=1,found=int(r['found']),pointer_moved=int(r['pointer_moved']),
                                      front_moved=int(r['front_moves']>0)))
    exposure[platform]=by
focus={}
for pos in ('before','after'):
    r=load('field/focus-'+pos+'.jsonl')
    focus[pos]={k:r[k] for k in ('case','browser_focus','interruptions','other_tab_focused')}
assert focus['before']['browser_focus']==focus['after']['browser_focus']==[True,True,True]
assert focus['before']['interruptions']==['blur'] and not focus['after']['interruptions']
print(json.dumps(dict(files=files,tabs=tabs,front=front,narrow=narrow,exposure=exposure,focus=focus),indent=2))
