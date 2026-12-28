"""How long is the first call from a server that was not running?   python3 -B cold.py NAME MODEL.gguf SERVER OUT.jsonl
long    = the prompt used so far, with the rules and examples
short   = one line and the request, for a model that was trained and needs no rules
restore = the long prompt, but its fixed part was read once before and saved to disk. Loaded back before every call
Each is tried with and without llama.cpp's second copy of the weights, in a new server each time. Answers here are from untrained models: only time counts, and whether restore gives the same answer as long.
"""
import json,os,signal,subprocess,sys,time
from pathlib import Path
from urllib.request import Request,urlopen
from calls import SCHEMA
P='http://127.0.0.1:8080';SHORT='Computer steps as JSON.'
def post(u,d):return json.loads(urlopen(Request(P+u,json.dumps(d).encode(),{'Content-Type':'application/json'}),timeout=600).read())
def start(server,model,extra):
    # Drop the disk cache, as after a long idle time.
    subprocess.run(['sudo','sh','-c','sync; echo 3 > /proc/sys/vm/drop_caches'],check=False)
    t=time.monotonic();p=subprocess.Popen([server,'-m',model,'--reasoning','off','-c','2048','--parallel','1','--cache-ram','0','--slot-save-path',os.getcwd()+'/slots/','--port','8080',*extra],stdin=subprocess.DEVNULL,stdout=open('server.log','a'),stderr=subprocess.STDOUT)
    while time.monotonic()-t<180:
        try:urlopen(P+'/health',timeout=2).read();return p,1000*(time.monotonic()-t)
        except OSError:
            if p.poll() is not None:break
            time.sleep(.02)
    raise SystemExit('server did not start: '+Path('server.log').read_text()[-600:])
def stop(p):p.send_signal(signal.SIGTERM);p.wait(60)
render=lambda m:post('/apply-template',dict(messages=m))['prompt']
def say(text):
    t=time.monotonic();r=post('/completion',dict(prompt=text,temperature=0,n_predict=160,cache_prompt=True,json_schema=SCHEMA));k=r['timings'];return dict(ms=round(1000*(time.monotonic()-t)),read=k['prompt_n'],read_ms=round(k['prompt_ms']),wrote=k['predicted_n'],text=r['content'])
def main(name,model,server,out):
    Path('slots').mkdir(exist_ok=True);R=[json.loads(l)['input'] for l in Path('requests/train/dev.jsonl').read_text().splitlines()[:6]]
    for extra in([],['--no-repack']):
        first={}
        for v in('long','short','restore'):
            p,_=start(server,model,extra);M=[[dict(role='system',content=SHORT),m[-1]] for m in R] if v=='short' else R;T=[render(m) for m in M]
            if v=='restore':
                fixed=os.path.commonprefix([render(R[0][:-1]+[dict(role='user',content=x)]) for x in('Alpha','Zulu')]);assert all(t.startswith(fixed) for t in T)
                post('/completion',dict(prompt=fixed,n_predict=0,cache_prompt=True));saved=post('/slots/0?action=save',dict(filename='fixed.bin'))
            stop(p);p,load=start(server,model,extra);C=[]
            for t in T:
                a=time.monotonic()
                if v=='restore':post('/slots/0?action=restore',dict(filename='fixed.bin'))
                b=1000*(time.monotonic()-a);x=say(t);x['restore_ms']=round(b);C.append(x)
            stop(p);first[v]=C;later=sorted(x['ms']+x['restore_ms'] for x in C[1:])[len(C)//2]
            row=dict(model=name,repack=not extra,prompt=v,load_ms=round(load),first_ms=C[0]['ms']+C[0]['restore_ms'],total_first_ms=round(load)+C[0]['ms']+C[0]['restore_ms'],later_ms=later,tokens_read_first=C[0]['read'],tokens_read_later=[x['read'] for x in C[1:]],restore_ms=C[0]['restore_ms'],file_mb=round(saved['n_written']/1e6) if v=='restore' else None,same_as_long=sum(a['text']==b['text'] for a,b in zip(C,first['long'])))
            print(json.dumps(row),flush=True);open(out,'a').write(json.dumps(row)+'\n')
if __name__=="__main__":main(*sys.argv[1:])
