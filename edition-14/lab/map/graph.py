"""Synthetic editor. Role/name observations, learned routes and an independent effect log."""
import collections,itertools,json,os,shutil,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
from playwright.sync_api import sync_playwright
from controller import prompts

HTML="""<style>button{font-size:17px;padding:9px;margin:5px}</style><main></main>"""
INIT="""variant=>{
 let panel='Start', enabled=new Set();
 window.log=[];
 let links={Start:['Help','Preferences','Review'],Preferences:['Appearance','Typing','Back'],
          Appearance:['Lines','Wrap','Back'],Typing:['Indent','Back'],Help:['Back'],Review:['Back']};
 function draw(){
   const main=document.querySelector('main');main.replaceChildren();
   let h=document.createElement('h1');h.textContent=panel;main.append(h);
   let list=[...(links[panel]||[])];
   if(variant==='reorder')list.reverse();
   if(variant==='split'&&panel==='Preferences')list=['Advanced','Back'];
   if(panel==='Advanced')list=['Appearance','Typing','Back'];
   if(variant==='duplicate'&&panel==='Start')list.push('Preferences');
   if(variant==='decoy'&&panel==='Start')list.unshift('Archive');
   if(variant==='missing'&&panel==='Start')list=list.filter(x=>x!=='Preferences');
   if(variant==='rename'&&panel==='Start')list=list.map(x=>x==='Preferences'?'Options':x);
   for(const name of list){
     const b=document.createElement('button');b.textContent=name;
     if(['Wrap','Indent','Lines'].includes(name))b.setAttribute('aria-pressed',enabled.has(name));
     b.onclick=()=>{
       if(['Wrap','Indent','Lines'].includes(name)){
         const actual=variant==='drift'?'Other':name;
         window.log.push(actual);if(enabled.has(name))enabled.delete(name);else enabled.add(name);
       }else panel=name==='Back'?'Start':name==='Options'?'Preferences':name;
       draw();
     };main.append(b);
   }
 };draw()
}"""
def load(p,v):
    p.set_content(HTML)
    p.evaluate(INIT,v)
def read(p):
    # The controller receives the live accessibility projection alone.
    import re
    raw=p.locator('main').aria_snapshot()
    screen=re.search(r'heading "([^"]+)"',raw)[1]
    buttons=re.findall(r'button "([^"]+)"',raw)
    return screen,buttons,raw

def act(p,name):
    b=p.get_by_role('button',name=name,exact=True)
    if b.count()!=1 or not b.is_enabled():return False
    b.evaluate('(x)=>x.focus()')
    b.press('Enter')
    return True

def discover(p,v):
    # Black-box breadth first exploration restricted to a resettable local fixture.
    queue=collections.deque([[]])
    seen=set()
    paths={}
    transitions=[]
    probes=reads=0
    while queue:
        path=queue.popleft()
        load(p,v)
        for prior in path:assert act(p,prior['button'])
        screen,buttons,raw=read(p)
        reads+=1
        if screen in seen:continue
        seen.add(screen)
        for label in buttons:
            if buttons.count(label)!=1:continue
            load(p,v)
            for prior in path:assert act(p,prior['button'])
            assert act(p,label)
            probes+=1
            after,_,projection=read(p)
            reads+=1
            edge=dict(panel=screen,button=label,after=after)
            transitions.append(edge)
            if '[pressed]' in projection:
                paths[label]=path+[edge]
            elif after not in seen and len(path)<5:queue.append(path+[edge])
    return dict(steps=transitions,paths=paths,panels=sorted(seen),probe_count=probes,reads=reads)


class Harness:
    def __init__(self,model,binding,path):
        self.binding=binding
        if binding=='mail':
            self.db=sqlite3.connect(path)
            self.db.execute('CREATE TABLE q (id INTEGER PRIMARY KEY, request TEXT, reply TEXT)')
        self.proc=subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('controller.py')),model,binding,str(path)],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    def request(self,msg):
        body=json.dumps(msg)
        if self.binding=='lines':
            self.proc.stdin.write(body+'\n')
            self.proc.stdin.flush()
            return json.loads(self.proc.stdout.readline())
        with self.db:i=self.db.execute('INSERT INTO q(request) VALUES (?)',(body,)).lastrowid
        for _ in range(1500):
            r=self.db.execute('SELECT reply FROM q WHERE id=?',(i,)).fetchone()[0]
            if r:return json.loads(r)
            time.sleep(.005)
        raise RuntimeError('No controller response')
    def close(self):
        if self.binding=='mail':
            with self.db:self.db.execute("INSERT INTO q(request) VALUES ('stop')")
            self.db.close()
        self.proc.stdin.close()
        assert self.proc.wait(timeout=10)==0

def execute(p,v,goal,paths,kind,agents=None,text='',cut=-1):
    load(p,v)
    steps=paths.get(goal,[])
    before=read(p)
    calls=[]
    clicks=[]
    reason='missing_path'
    epoch=0
    if kind=='pinned' and v!='base':
        reason='revision_changed'
    elif steps:
        for i,s in enumerate(steps):
            state,buttons,_=read(p)
            b=s['button']
            if agents:
                epoch=int(i>=cut)
                message={'epoch':epoch,'task':text,'options':{k:r[i]['button'] for k,r in paths.items() if i<len(r)}}
                cmd=agents[epoch].request(message)
                calls.append(cmd)
                if cmd['epoch']!=epoch or cmd['label']!=goal or cmd['proposal']!=b:
                    reason='controller_disagreement'
                    break
            if kind=='ordinal':
                # In this arm use only original position (detached fixture).
                original={'Start':['Help','Preferences','Review'],'Preferences':['Appearance','Typing','Back'],
                          'Typing':['Indent','Back'],'Appearance':['Lines','Wrap','Back']}
                pos=original[s['panel']].index(b)
                if pos>=len(buttons):reason='missing_position';break
                b=buttons[pos]
            elif s['panel']!=state or buttons.count(b)!=1:
                reason='ambiguous_or_stale'
                break
            if not act(p,b):reason='unavailable';break
            clicks.append(b)
            after,_,raw=read(p)
            if kind!='ordinal' and after!=s['after']:
                reason='bad_transition'
                break
        else:
            reason='reported' if f'button "{goal}" [pressed]' in raw else 'no_confirmation'
    effects=p.evaluate('window.log')
    return dict(variant=v,goal=goal,kind=kind,cut=cut,calls=calls,inputs=clicks,reason=reason,effects=effects,
                correct=effects==[goal] and reason=='reported',wrong=any(e!=goal for e in effects),
                false_report=reason=='reported' and effects!=[goal],initial=before[1])

def main(browser):
    ctx=browser.new_context(offline=True)
    p=ctx.new_page()
    p.set_default_timeout(1800)
    maps={v:discover(p,v) for v in ['base','split','rename','missing']}
    assert len(maps['base']['paths'])==3
    paths=maps['base']['paths']
    results=[]
    for v,goal,arm in itertools.product(['base','reorder','rename','split','duplicate','missing','drift','decoy'],prompts,
                                       ['ordinal','semantic','pinned','remap']):
        selected=maps.get(v,maps['base'])['paths'] if arm=='remap' else paths
        results.append(execute(p,v,goal,selected,arm))
    holds=[]
    with tempfile.TemporaryDirectory() as tmp:
        agents=[Harness(m,b,Path(tmp)/f'q{i}') for i,(m,b) in enumerate([('nb','lines'),('knn','mail')])]
        try:
            model_runs={}
            for j,a in enumerate(agents):
                model_runs[j]=[dict(prompt=q,truth=k,answer=a.request({'task':q,'epoch':0,'options':{}})['label'])
                               for k,qs in prompts.items() for q in qs]
            for target,questions in prompts.items():
                for index,q in enumerate(questions):
                    for direction in (1,-1):
                        cut=index%2+1
                        trace=execute(p,'base',target,paths,'switch',agents[::direction],q,cut)
                        trace.update(prompt=q,direction=direction)
                        holds.append(trace)
        finally:
            for agent in agents:agent.close()
    ctx.close()
    return dict(browser=browser.version,maps=maps,trials=results,handoffs=holds,models=model_runs)

if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        result=main(browser)
        browser.close()
    Path('graph.json').write_text(json.dumps(result,indent=2))
    for group in ('trials','handoffs'):
        print(group,collections.Counter((x['kind'],x['reason'],x['wrong']) for x in result[group]))

