"""Does knowing an application beforehand help? python3 -B maps.py OUTPUT COHORT REPEATS

fresh  read the whole window for every request
warm   keep a picture from events, read again only when an event says so
saved  warm, and a stored route for each known command, bound to one application build. A step is taken only if the live control
       at the stored place carries the stored name. A new build, or a mismatch, drops the route and looks normally
mark   no stored routes. Before use it reads a small mark from the application, and the whole window only if that differs
trust  control: like saved, but believes its picture and its routes without looking
Every arm shares one last step: the control is held, its name and the open document are checked, then it is clicked.
The application writes down each effect itself. Hidden menu entries exist only while their menu is open.
"""
import hashlib,json,os,platform,sys,tempfile,time
from collections import Counter
from pathlib import Path
from playwright.sync_api import sync_playwright

PAGE=r'''<!doctype html><meta charset=utf-8><title>Maps</title><div id=root></div><script>
const q=new URLSearchParams(location.search),build=q.get('build')||'1',moved=q.get('moved')==='1';
let seq=0,serial=0,open=null,sub=null,doc=q.get('doc')||'report',picked=false;const events=[],effects=[];
const M=()=>{const file=['New','Open','Save'],exp=moved||build==='2'?['Delete all','PDF','Text']:['PDF','Text','Image'];
 const tools=moved||build==='2'?['Spelling','Export']:['Spelling','Count'];if(!(moved||build==='2'))file.push('Export');
 return{File:file,Edit:['Undo','Redo','Select all'],View:['Zoom in','Zoom out'],Tools:tools,Help:['About'],_exp:exp}};
const act=(n)=>{effects.push(n+':'+doc+(picked?':all':''))};
function draw(){serial++;const m=M(),b=(n,f)=>{const e=document.createElement('button');e.textContent=n;e.onclick=v=>{v.stopPropagation();f()};return e};root.replaceChildren();
 const bar=document.createElement('nav');for(const k of Object.keys(m).filter(k=>k[0]!=='_'))bar.append(b(k,()=>change('menu',()=>{open=open===k?null:k;sub=null})));root.append(bar);
 if(open){const u=document.createElement('menu');for(const n of m[open])u.append(b(n,()=>n==='Export'?change('menu',()=>{sub='exp'}):change('command',()=>{if(n==='Select all')picked=true;act(n);open=sub=null})));root.append(u)}
 if(sub){const u=document.createElement('menu');for(const n of m._exp)u.append(b(n,()=>change('command',()=>{act(n);open=sub=null})));root.append(u)}
 const t=document.createElement('main');t.append(b('Share',()=>act('Share')));for(let i=0;i<600;i++){const p=document.createElement('p');p.textContent='Line '+i;t.append(p)}root.append(t);const h=document.createElement('h1');h.textContent=doc;root.prepend(h)}
function change(kind,f){f();draw();events.push({seq:++seq,kind})}
window.other=()=>change('document',()=>{doc=doc==='report'?'letter':'report'});
window.mark=()=>({serial,doc,build,open,sub});
window.list=()=>({...mark(),seq,nodes:[...root.querySelectorAll('*')].map((e,i)=>({i,tag:e.tagName,name:e.children.length?'':e.textContent}))});
window.nth=i=>root.querySelectorAll('*')[i];draw();
</script>'''
# name: (path of names, wanted effect)
JOURNEYS=dict(visible=(['Share'],'Share:report'),hidden=(['PDF'],'PDF:report'),known_steps=(['Select all','PDF'],'PDF:report:all'))
MENUS=('File','Edit','View','Tools','Help')
class Seen:
    def __init__(self,page,arm,store):
        self.p,self.arm,self.store=page,arm,store
        self.nodes=self.calls=self.clicks=0
        self.state=None
        self.lose=set()
    def read(self):
        self.state=self.p.evaluate('()=>list()')
        self.calls+=1
        self.nodes+=len(self.state['nodes'])
    def hear(self):
        """Take new events. Some are lost on purpose, and a lost one can be seen only if a later number arrives."""
        e=[x for x in self.p.evaluate('s=>events.filter(e=>e.seq>s)',self.state['seq']) if x['seq'] not in self.lose]
        if e:self.state=None
    def look(self):
        if self.arm=='fresh' or not self.state:return self.read()
        self.hear()
        if not self.state:return self.read()
        if self.arm=='mark':
            self.calls+=1
            m=self.p.evaluate('()=>mark()')
            if any(self.state[k]!=m[k] for k in m):self.read()
    def find(self,name):return [n for n in self.state['nodes'] if n['tag']=='BUTTON' and n['name']==name]
    def click(self,name,doc):
        """The shared last step. trust skips it."""
        hits=self.find(name)
        if len(hits)!=1:return 'none' if not hits else 'ambiguous'
        h=self.p.evaluate_handle('i=>nth(i)',hits[0]['i']).as_element()
        if self.arm!='trust':
            ok=bool(h) and h.evaluate("(e,[n,d])=>e.isConnected&&e.tagName==='BUTTON'&&e.textContent===n&&mark().doc===d",[name,doc])
            self.calls+=1
            if not ok:
                self.state=None
                return 'changed'
        if not h:return 'changed'
        h.click(timeout=1500)
        self.clicks+=1
        return 'done'
    def explore(self,name,doc):
        """Without a route the command has to be looked for, one menu after another. Returns the route that worked."""
        for route in [[m] for m in MENUS]+[[m,'Export'] for m in MENUS]:
            good=True
            for step in route:
                self.look()
                if self.p.evaluate('()=>mark().open')==step:continue
                if self.click(step,doc)!='done':
                    good=False
                    break
            self.look()
            if good and self.find(name):return route
        return None
    def one(self,name,doc):
        key=lambda:f"{self.p.evaluate('()=>mark().build')}/{name}"
        for _ in range(3):
            self.look()
            if self.state['doc']!=doc:return 'other_document'
            route=self.store.get(key()) if self.arm in ('saved','trust') else None
            if route is not None and not self.find(name):
                for step in route:
                    self.look()
                    if self.arm!='trust' and self.p.evaluate('()=>mark().open')==step:continue
                    if self.click(step,doc)!='done':
                        route=None   # The place no longer carries the name. Look normally.
                        self.store.pop(key(),None)
                        break
                self.look()
            if not self.find(name) and self.arm!='trust':
                route=self.explore(name,doc)
                if route is None:return 'not_found'
            r=self.click(name,doc)
            if r=='done':
                if self.arm=='saved' and route:self.store[key()]=route
                return 'done'
            if r!='changed':return r
        return 'gave_up'
def main(out,cohort,repeats):
    rows=[]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,sync_playwright() as pw:
        f=Path(d)/'m.html'
        f.write_text(PAGE)
        b=pw.chromium.launch(executable_path=os.environ.get('CU_CHROMIUM','/usr/bin/chromium'))
        page=b.new_page()
        # What was learned beforehand, on the old build, by a run of its own. Its cost is reported, not hidden.
        learned={}
        page.goto(f.as_uri())
        s=Seen(page,'saved',learned)
        t=time.monotonic()
        for n in ('PDF','Select all'):s.one(n,'report')
        setup=dict(ms=round(1000*(time.monotonic()-t)),nodes=s.nodes,clicks=s.clicks,routes=dict(learned))
        for rep in range(int(repeats)):
            for journey,(names,want) in JOURNEYS.items():
                for case in ('same','new_build','moved_silently','document_changed','document_changed_unheard'):
                    for arm in ('fresh','warm','saved','mark','trust'):
                        page.goto(f.as_uri()+'?'+dict(new_build='build=2',moved_silently='moved=1').get(case,''))
                        s=Seen(page,arm,dict(learned))
                        s.read()   # The window had been looked at once before the request came.
                        base=(s.nodes,s.calls)
                        if case.startswith('document'):
                            page.evaluate('()=>other()')
                            if case.endswith('unheard'):s.lose={1}
                        t=time.monotonic()
                        said='done'
                        for n in names:
                            said=s.one(n,'report')
                            if said!='done':break
                        ms=1000*(time.monotonic()-t)
                        got=page.evaluate('()=>effects')
                        should=not case.startswith('document')
                        wrong=[x for x in got if not x.startswith(('Select all:report','Share:report','PDF:report'))]
                        result='wrong_effect' if wrong else 'done' if want in got and should else 'effect_when_it_should_stop' if got and not should else 'abstained' if not should else 'missed'
                        rows.append(dict(id=len(rows)+1,journey=journey,case=case,variant=arm,rep=rep,result=result,said=said,effects=got,ms=round(ms,1),nodes=s.nodes-base[0],calls=s.calls-base[1],clicks=s.clicks))
        version=b.version
        b.close()
    Path(out).write_text(json.dumps(dict(cohort=cohort,browser=version,platform=platform.platform(),source=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),setup=setup,rows=rows)))
    print('setup',setup)
    for k,v in sorted(Counter((r['case'],r['journey'],r['variant'],r['result']) for r in rows).items()):print(*k,v)
    for j in JOURNEYS:
        for a in ('fresh','warm','saved','mark','trust'):
            x=[r for r in rows if r['journey']==j and r['variant']==a and r['case']=='same']
            med=lambda k:sorted(r[k] for r in x)[len(x)//2]
            print(j,a,'median ms',med('ms'),'nodes',med('nodes'),'clicks',med('clicks'),'done',sum(r['result']=='done' for r in x),'of',len(x))
if __name__=='__main__':main(*sys.argv[1:])
