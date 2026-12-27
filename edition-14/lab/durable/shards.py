"""Run one study in parallel processes and merge every row, including failures.

python3 -B shards.py SCRIPT OUTPUT SHARDS [ARGS...]   runs SCRIPT PART ARGS... SHARD SHARDS and keeps no row out.
"""
import hashlib,json,subprocess as sp,sys,tempfile
from collections import Counter
from pathlib import Path
CORE='ledger.py device.py link.py drivers.py receiver.html runner.py weakened.py harness.py oracle.py lines.py desktop.py gtk_host.py shards.py attention.py editor.py editor.lua geany.py'.split()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sources(*more):return {n:sha(Path(__file__).with_name(n)) for n in (*CORE,*more)}
def merge(parts):
    head={k:v for k,v in parts[0].items() if k not in ('rows','summary')}
    assert all({k:v for k,v in p.items() if k not in ('rows','summary')}==head for p in parts),'shards ran under different conditions'
    rows=sorted((r for p in parts for r in p['rows']),key=lambda r:r['id'])
    assert len({r['id'] for r in rows})==len(rows)
    return dict(head,shards=len(parts),rows=rows)
def main(script,out,n,*args):
    n=int(n)
    with tempfile.TemporaryDirectory(prefix='cu-shards-') as tmp:
        ps=[sp.Popen([sys.executable,'-B',script,f'{tmp}/{i}.json',*args,str(i),str(n)],stdout=sp.DEVNULL) for i in range(n)]
        codes=[p.wait() for p in ps]
        parts=[json.loads(p.read_text()) for i in range(n) if (p:=Path(tmp)/f'{i}.json').exists()]
        if any(codes) or len(parts)!=n:
            print('shard exit codes',codes,file=sys.stderr)
            if parts:Path(out+'.partial').write_text(json.dumps(parts))
            raise SystemExit(1)
        data=dict(merge(parts),sources=sources(Path(script).name))
    if any('variant' in r for r in data['rows']):
        data['summary']={v:dict(Counter(r['result'] for r in data['rows'] if r['variant']==v)) for v in dict.fromkeys(r['variant'] for r in data['rows'])}
    with Path(out).open('x') as f:
        # One row per line keeps later diffs and audits readable.
        f.write(json.dumps({k:v for k,v in data.items() if k!='rows'},indent=1)[:-2]+',\n "rows": [\n'+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':')) for r in data['rows'])+'\n]}\n')
    print(json.dumps(data.get('summary',len(data['rows']))))
if __name__=='__main__':main(*sys.argv[1:])
