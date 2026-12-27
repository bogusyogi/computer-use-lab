"""Check archived observations without starting applications or fitting a model."""
from pathlib import Path
from collections import Counter
import hashlib, json, subprocess, sys
root=Path(__file__).resolve().parent
def read(name):
    return json.loads((root/'lab'/name).read_text())
def ensure(ok,label):
    if not ok:raise ValueError(label)
if not __debug__:raise SystemExit('Leave assertions enabled')
def listed(name):return dict(reversed(line.split('  ',1)) for line in (root/name).read_text().splitlines())
def sha(path):return hashlib.sha256((root/path).read_bytes()).hexdigest()
now=listed('SHA256SUMS')
for path,digest in now.items():ensure(sha(path)==digest,path)
files={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
ensure(files-{'SHA256SUMS'}==set(now),('unlisted or missing',files^set(now)))
print('SHA256SUMS',len(now),'matched')
# Edition 12 is history. These documents and builders moved on. Everything else, every recording included, must be unchanged.
# Edition 15 added two optional reply fields to the wire format, in its chapter and in the schema built from it.
MOVED={'02-contract.md','examples/Core.schema.json','README.md','START-HERE.md','NEXT.md','REPRODUCE.md','Verification.md','Computer-Use.html','verify_handoff.py','tools/render.py','tools/shell.html'}
for name in ('supplement/Edition12.sha256','supplement/Edition12-handoff.sha256'):
    old=listed(name)
    changed={path for path,digest in old.items() if sha(path)!=digest}
    ensure(changed<=MOVED,changed-MOVED)
    print(name,len(old)-len(changed),'unchanged,',len(changed),'moved on:',*sorted(changed))
for key,counts in [
 ('subject/tabs',dict(copy_verified=12,saved=9,held=15,occupied=3,held_revision=3,wrong_tab=12,wrong_draft=9)),
 ('subject/geany',dict(held=21,saved=12,wrong_bytes=9,stale_revision=3,replaced_subject=3,wrong_tab=6)),
 ('subject/buffer',dict(saved=33,held=72,wrong_bytes=12,extra_write=6,stale_revision=3,wrong_tab=3,wrong_path=3)),
 ('extended/recipients-repeat',dict(newer=3,A=15,B=15,none=9)),
 ('extended/wordcheck',dict(saved=39,held=6)),('extended/wordcheck-key',dict(saved=6)),
 ('extended/journey',dict(verified=9,guarded=9,unresolved=3))]:
    rows=read(key+'.json')['rows']
    ensure(Counter(r['result'] for r in rows)==counts,key)
    print(key,len(rows))
for app in ('mouse','recipients-repeat'):
    rows=read('extended/'+app+'.json')['rows']
    for kind in ('menu','button'):
        trials=[r for r in rows if r['kind']==kind and r['which']=='old' and r['change']=='same' and r['acquire']!=r['dispatch']]
        ensure(len(trials)==6,app)
        for r in trials:
            expected='AB'[r['dispatch']] if app=='mouse' else 'AB'[r['acquire']] if kind=='menu' else 'none'
            ensure(r['result']==expected,(app,r['id']))
q=read('extended/rankings.json')
ensure(sum(len(g['questions']) for g in q['groups'])==1892,'ranking count')
d=read('device/runs.json')
for k in ('cli','node','mcp'):ensure(d['clients'][k]==d['clients']['python'],k)
for k,v in d['challenges'].items():
    ensure(len(v['trace']['commits'])==int(k in ('compete','stop_after')),k)
subprocess.run([sys.executable,'-B','lab/paired/audit.py','lab/paired/recorded'],cwd=root,check=True)
# Edition 13's campaign was made by Edition 13's code, so its file pins are not compared here.
subprocess.run([sys.executable,'-B','-c',"import sys;sys.path.insert(0,'lab/durable');import audit;from pathlib import Path;assert audit.check(Path('lab/durable/recorded/campaign'),current=False)['eligible_for_review']"],cwd=root,check=True)
# The same holds for Edition 14's. Its code is kept in lab/durable/frozen14 and compared there.
for n,h in json.loads((root/'lab/durable/recorded14/final/campaign/manifest.json').read_text())['files'].items():ensure(sha('lab/durable/frozen14/'+n)==h,n)
subprocess.run([sys.executable,'-B','-c',"import sys;sys.path.insert(0,'lab/durable');import audit;from pathlib import Path;assert audit.check(Path('lab/durable/recorded14/final/campaign'),current=False)['eligible_for_review']"],cwd=root,check=True)
subprocess.run([sys.executable,'-B','lab/durable/audit.py','lab/durable/recorded15/campaign'],cwd=root,check=True)
print('Archived evidence checks passed. No live target was run.')
