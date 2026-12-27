"""Neovim 0.10.4 runs one fresh, isolated two-tab process per case."""
import os,sys,json,random,tempfile,subprocess as sp
from pathlib import Path
from collections import Counter

def run(prefix,output):
    binary=prefix/'usr/bin/nvim'
    lib=prefix/'usr/lib/x86_64-linux-gnu'
    runtime=prefix/'usr/share/nvim/runtime'
    lua=Path(__file__).resolve().with_suffix('.lua')
    variants=['stable','switch','revision','aba','retarget','reopen','replace','external','bom','format','extra']
    plan=[('ambient','switch'),('ambient','stable')]+[(r,c) for r in ['handle','guard','refuse_hooks','plain']
       for c in variants if r!='handle' or c not in ('external','replace')]
    jobs=[(r,c,text) for r,c in plan for text in ('alpha','cafe\u0301','Δ 漢字 👩🏾‍🔬')]
    random.Random(921).shuffle(jobs)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-buffers-') as root:
        for i,(route,change,draft) in enumerate(jobs):
            home=Path(root)/str(i)
            home.mkdir()
            env=dict(PATH='/usr/bin:/bin',HOME=str(home),TMPDIR=str(home),LC_ALL='C.UTF-8',
                     VIMRUNTIME=str(runtime),LD_LIBRARY_PATH=str(lib),ARM=route,CHANGE=change,FIRST=draft)
            for name,s in zip(('a','b'),('L\n','R\n')):
                (home/name).mkdir()
                (home/name/'same.txt').write_text(s)
            row=dict(id=i,route=route,change=change,draft=draft)
            try:
                proc=sp.run([binary,'--headless','-u','NONE','-i','NONE','-n','--noplugin','-l',lua],
                        env=env,cwd=home,capture_output=True,timeout=6)
                if proc.returncode:
                    print(proc.stderr.decode()[-450:],file=sys.stderr)
                    raise RuntimeError('editor error')
                row.update(json.loads((home/'readback.json').read_text()))
                a,b,new,extra=[(home/k).read_bytes().decode() if (home/k).exists() else None
                            for k in ['a/same.txt','b/same.txt','new.txt','extra.txt']]
                row.update(disk=[a,b],elsewhere=new,extra=extra)
                expected='external\n' if change=='external' else 'L\n'
                if b!='R\n':result='wrong_tab'
                elif new is not None:result='wrong_path'
                elif extra is not None:result='extra_write'
                elif row['reply']!='sent':result='held' if a==expected else 'hold_leak'
                elif a!=draft+'\n':result='wrong_bytes'
                elif change=='aba':result='stale_revision'
                elif change=='replace':result='replaced_file'
                elif row['before']['current']!=row['after']['current']:result='changed_current'
                elif not row['after']['sibling_modified'] or row['after']['modified']:result='dirty_mismatch'
                else:result='saved'
                row['result']=result
            except Exception as e:
                row.update(result='error',reason=type(e).__name__)
            rows.append(row)
            if i==0 and row['result']=='error':break
    report=dict(rows=rows,summary=dict(Counter(x['result'] for x in rows)))
    print(report['summary'])
    with output.open('x') as f:json.dump(report,f,indent=2,ensure_ascii=False)

if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
