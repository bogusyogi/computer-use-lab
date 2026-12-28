from pathlib import Path
import json,statistics as s,collections as c
base=Path('results/final')
def rows(p):return json.loads(p.read_text())['rows']
def groups(a,key):
 g=c.defaultdict(list)
 for r in a:g[key(r)].append(r)
 return g
for f in sorted(base.glob("browser*")):
 a=[r for r in rows(f) if r['case'].endswith('random')]
 print(f.stem,len(a),c.Counter(r['result'] for r in a),len(set(r['wait'] for r in a)))
for k,a in sorted(groups([dict(r,os=j['os'],arm=j['arm']) for f in (base/'together').rglob('*.json') for j in [json.loads(f.read_text())] for r in j['rows']],lambda r:(r['os'],r['arm'])).items()):
 print(k,len(a),c.Counter(r['result'] for r in a))
 if k[1]=='lean':
  for fault,v in groups(a,lambda r:r['fault']).items():
   print(' ',fault,c.Counter(r['result'] for r in v),'archive',sum('archive' in r['log'] for r in v),'typed',sorted(set(r['typed'] for r in v)))
for f in sorted((base/'macmap').glob('*job*')):
 a=rows(f);print(f.name)
 for arm in ['warm','saved']:
  print(arm,[(k,len(v),round(s.median(r['whole_ms'] for r in v)),sum(r['result']=='done' for r in v)) for k,v in groups([r for r in a if r['arm']==arm],lambda r:r['case']).items()])
for f in sorted((base/'speech').glob('*')):
 for k,a in groups(rows(f),lambda r:r['kind']).items():
  b=[r for r in a if r.get('event')!=None]
  print(f.name[6],k,len(a),len(b),[round(s.median(r['event']-r['onset'] for r in b)),max(r['last_key']-r['event'] for r in b),max(r['keys_after_onset'] for r in b)] if b else '-')
for f in [base/'control.json',base/'maps.json']:
 print(f.name,len(rows(f)),c.Counter(r['result'] for r in rows(f)))
