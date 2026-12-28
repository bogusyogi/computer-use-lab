"""Does saving the fixed part of the prompt change the answer?   python3 -B same.py NAME MODEL.gguf SERVER OUT.jsonl
whole, again = the prompt read in one go, nothing reused, in two separate processes
split        = the fixed part read first, then the rest, in one process. Nothing goes to disk
restore      = the fixed part loaded back from disk, then the rest
"""
import json,os,sys
from pathlib import Path
from calls import SCHEMA
import cold
from cold import post,render,start,stop
def say(t,reuse):
    r=post('/completion',dict(prompt=t,temperature=0,n_predict=160,cache_prompt=reuse,json_schema=SCHEMA));return r['content'],r['timings']['prompt_n']
def main(name,model,server,out):
    Path('slots').mkdir(exist_ok=True);cold.subprocess.run=lambda *a,**k:None  # no need to drop the disk cache: time is not measured
    R=[json.loads(l)['input'] for l in Path('requests/train/rules/dev.jsonl').read_text().splitlines()[:40]];A={}
    for v in('whole','again','split','restore'):
        p,_=start(server,model,[]);T=[render(m) for m in R];fixed=os.path.commonprefix([render(R[0][:-1]+[dict(role='user',content=x)]) for x in('Alpha','Zulu')])
        assert all(t.startswith(fixed) for t in T);read=lambda:post('/completion',dict(prompt=fixed,n_predict=0,cache_prompt=False))
        if v=='restore':
            read();post('/slots/0?action=save',dict(filename='fixed.bin'));stop(p);p,_=start(server,model,[])
        A[v]=[]
        for t in T:
            if v=='split':read()
            if v=='restore':post('/slots/0?action=restore',dict(filename='fixed.bin'))
            A[v].append(say(t,v in('split','restore')))
        stop(p)
    eq=lambda a,b:sum(x[0]==y[0] for x,y in zip(A[a],A[b]))
    row=dict(model=name,n=len(R),whole_again=eq('whole','again'),whole_split=eq('whole','split'),whole_restore=eq('whole','restore'),split_restore=eq('split','restore'),tokens_read={v:A[v][0][1] for v in A})
    print(json.dumps(row),flush=True);open(out,'a').write(json.dumps(dict(row,answers={v:[x[0] for x in A[v]] for v in A}))+'\n')
main(*sys.argv[1:])
