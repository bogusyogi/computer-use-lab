"""An owned catalogue with virtualized rows, an independent selection log and a sibling tab."""
from pathlib import Path
import json
import os
import resource
import subprocess
from time import perf_counter_ns

WIDTH=640
HEIGHT=426
HEAD="""<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Palette</title>
<style>
body{margin:24px;font:18px sans-serif;color:#273147}
h1{font-size:24px;line-height:28px;margin:0 0 16px}
#grid{display:flex; flex-direction:column; gap:10px}
.item{position:relative; width:300px; height:76px}
button{width:300px; height:76px; background:white; font-size:30px; border:1px solid navy; border-radius:7px}
canvas{display:block; width:240px; height:48px; margin:auto; background:#fff}
#cover{display:none; position:absolute; inset:0; background:#525873; color:white; text-align:center; padding:24px}
</style><h1>Choose a swatch</h1><div id="grid" role="list" aria-label="Swatches"></div>
<p id="result" role="status">No preview</p>"""
MAKE="""arg=>{
  const rows=arg.cards, container=document.querySelector('#grid'), selected=document.querySelector('#result');
  const log=[], slots=[]; let page=0, revision=1;
  for (let k=0;k<3;k++) {
    const item=document.createElement('div'), field=document.createElement('button');
    item.className='item'; item.setAttribute('role','listitem');
    item.setAttribute('aria-setsize',String(rows.length));
    item.style.order=String(arg.reorder?[1,2,0][k]:k);
    field.dataset.slot=String(k);
    item.append(field); container.append(item);
    slots.push([item,field]);
    field.onclick=e=>{
       const current=rows[page*3+k];
       log.push([current.id,e.isTrusted,revision]);
       selected.textContent='Preview '+current.name;
    };
  }
  const cover=document.createElement('div');cover.id='cover';cover.textContent='Panel open';
  cover.onclick=()=>log.push(['panel',false,revision]);
  function show(number){
    if(!Number.isInteger(number)||number<0||number>=arg.pages)return false;
    cover.remove();page=number;
    for(let k=0;k<3;k++){
       const [row,field]=slots[k], rec=rows[3*page+k];
       field.dataset.row=rec.id;
       row.setAttribute('aria-posinset',String(3*page+k+1));
       field.replaceChildren();
       if(arg.ink.includes(3*page+k+1)){
         const c=document.createElement('canvas');c.width=240;c.height=48;
         c.setAttribute('aria-hidden','true');
         const ink=c.getContext('2d'); ink.fillStyle='#fff';ink.fillRect(0,0,240,48);
         ink.textAlign='center';ink.textBaseline='middle';ink.fillStyle='#182849';
         ink.font='30px "DejaVu Sans"';ink.fillText(rec.name,120,24);field.append(c);
       }else field.textContent=rec.name;
       if(arg.covered===3*page+k+1){row.append(cover);cover.style.display='block'}
    }
    return true;
  }
  show(0);
  window.catalogue={show,version:()=>[arg.doc,revision],audit:()=>[arg.doc,log,selected.textContent],
    changeOrder:()=>{rows.reverse();revision++;show(page)},
    list:()=>arg.provider?{version:[arg.doc,revision],items:rows.map((r,k)=>[r.id,k+1,r.name])}:null};
}"""
READ="""() => ({
  version:catalogue.version(),
  controls:[...document.querySelectorAll('button[data-slot]')].map(e=>{
    const item=e.parentElement;
    return [e.dataset.slot,e.dataset.row,+item.getAttribute('aria-posinset'),+item.getAttribute('aria-setsize')];
  })
})"""
LOCATE="""([slot,row,doc,rev,ink])=>{
  if (JSON.stringify(catalogue.version())!==JSON.stringify([doc,rev]))return 'revision';
  const el=document.querySelector('button[data-slot="'+slot+'"]');
  if(!el||el.dataset.row!==row||el.disabled||!el.isConnected)return 'stale';
  const node=ink?el.querySelector('canvas'):el;
  if(!node||!node.checkVisibility({visibilityProperty:true,opacityProperty:true}))return 'hidden';
  const r=node.getBoundingClientRect();
  for(const x of [r.left+3,r.left+r.width/2,r.right-3])for(const y of [r.top+3,r.top+r.height/2,r.bottom-3]){
    const point=document.elementFromPoint(x,y);
    if(point!==node&&!node.contains(point))return 'covered';
  }
  if (![r.x,r.y,r.width,r.height].every(Number.isInteger))return 'bounds';
  return [r.x,r.y,r.width,r.height];
}"""


def window(page):
    session=page.context.new_cdp_session(page)
    try:return session.send('Browser.getWindowForTarget')['windowId']
    finally:session.detach()


def ocr(data):
    before=resource.getrusage(resource.RUSAGE_CHILDREN)
    start=perf_counter_ns()
    result=subprocess.run(['/usr/bin/tesseract','stdin','stdout','-l','eng','--psm','7','tsv'],
                env={**os.environ,'OMP_THREAD_LIMIT':'1'},input=data,capture_output=True,timeout=8,check=True)
    after=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=round(((after.ru_utime-before.ru_utime)+(after.ru_stime-before.ru_stime))*1e6)
    rows=[]
    for line in result.stdout.decode().splitlines()[1:]:
        cols=line.split('\t',11)
        if len(cols)==12 and cols[0]=='5':
            rows.append([cols[-1],round(float(cols[-2]),4)])
    return rows,cpu,(perf_counter_ns()-start)//1000


class Hold(Exception):pass


class Surface:
    def __init__(self,browser,case,answer,interrupt):
        self.ctx=browser.new_context(service_workers='block',viewport=dict(width=WIDTH,height=HEIGHT),
                                     device_scale_factor=1,locale='en-US')
        self.ctx.set_offline(True)
        self.ctx.route('**/*',self.deny)
        self.doc='gallery'
        self.revision=1
        self.pages=case['pages']
        self.granted=case['grant']
        self.provider=case['provider']
        self.answer=answer['reply']
        self.interrupt=interrupt
        self.readable=True
        self.breakpoint=False
        self.doc_args=dict(doc=self.doc,cards=case['cards'],covered=case['covered'],pages=self.pages,
                           reorder=case['mode']=='reorder',ink=case['ink'],provider=self.provider)
        self.trace=dict(views=[],captures=[],steps=[],effects=[],asks=[],pair=[],notifications=0,
                        revocation=None,after_denial_reads=0,rejected=0,provider_reads=0)
        self.other=self.ctx.new_page()
        self.other.set_content('<title>Palette</title><p id="original">An open draft</p>')
        self.p=self.ctx.new_page()
        self.p.set_content(HEAD)
        self.p.evaluate(MAKE,self.doc_args)
        self.p.bring_to_front()
        self.trace['pair']=[self.p!=self.other,window(self.p)==window(self.other),self.p.title()==self.other.title()]
        self.s=self.ctx.new_cdp_session(self.p)
        self.s.send('Accessibility.enable')
        self.s.send('DOM.enable')
        self.current=0

    def deny(self,route):
        self.trace['rejected']+=1
        route.abort()

    def authority(self):
        if not self.readable:raise Hold(self.trace['revocation'])
        if self.p.is_closed():raise Hold('lost_page')

    def read(self,op):
        self.authority()
        if self.trace['revocation'] in ('owner','revoke','peer','image'):self.trace['after_denial_reads']+=1
        self.trace['steps'].append(op)

    def move(self,n):
        self.read('range')
        if not self.p.evaluate('n => catalogue.show(n)',n):raise Hold('partial')
        self.current=n

    def inventory(self):
        self.read('app_list')
        self.trace['provider_reads']+=1
        result=self.p.evaluate('catalogue.list()')
        if not result or result['version']!=[self.doc,self.revision]:raise Hold('revision')
        self.trace['provider_items']=result['items']
        return result['items']

    def view(self):
        self.read('ax')
        info=self.p.evaluate(READ)
        if info['version']!=[self.doc,self.revision]:
            raise Hold('revision')
        root=self.s.send('DOM.getDocument',{'depth':-1})['root']
        slots={}
        def visit(node):
            a=node.get('attributes',[])
            attrs=dict(zip(a[::2],a[1::2]))
            if 'data-slot' in attrs:slots[attrs['data-slot']]=node['backendNodeId']
            for child in node.get('children',[]):visit(child)
        visit(root)
        tree=self.s.send('Accessibility.getFullAXTree')['nodes']
        buttons={}
        for item in tree:
            if not item['ignored'] and item.get('role',{}).get('value')=='button':
                buttons[item['backendDOMNodeId']]=item.get('name',{}).get('value')
        rows=[]
        for slot,key,pos,count in info['controls']:
            node=slots.get(slot)
            if node is None or node not in buttons:raise Hold('node_unavailable')
            rows.append([slot,key,pos,count,node,buttons[node]])
        self.trace['views'].append(rows)
        return rows

    def interrupt_at(self,when):
        if self.breakpoint or not self.interrupt:return
        if (self.interrupt=='image')!=(when=='capture'):return
        self.breakpoint=True
        kind=self.interrupt
        self.trace['revocation']=kind
        self.trace['before_break']=len(self.trace['steps'])
        if kind in ('owner','revoke','peer','image'):
            self.readable=False
            if kind=='peer':self.other.bring_to_front()
        elif kind=='rows':
            self.p.evaluate('catalogue.changeOrder()')
        elif kind=='document':
            self.p.set_content(HEAD)
            self.p.evaluate(MAKE,self.doc_args|dict(doc='different'))
        elif kind!='stable':raise ValueError(kind)

    def locate(self,slot,key,ink):
        self.read('locate')
        box=self.p.evaluate(LOCATE,[slot,key,self.doc,self.revision,ink])
        if isinstance(box,str):raise Hold(box)
        x,y,w,h=box
        if not (0<=x<x+w<=WIDTH and 0<=y<y+h<=HEIGHT):raise Hold('bounds')
        return box

    def caption(self,slot,key):
        if not self.granted:raise Hold('region_off')
        self.interrupt_at('capture')
        x,y,w,h=self.locate(slot,key,True)
        if (w,h)!=(240,48):raise Hold('bounds')
        self.read('region')
        raw=self.p.screenshot(clip=dict(x=x,y=y,width=w,height=h),scale='css',type='png')
        words,cpu,elapsed=ocr(raw)
        self.trace['captures'].append([self.current,slot,key,[x,y,w,h],words,cpu,elapsed])
        if len(words)!=1 or words[0][1]<75 or not words[0][0].isalpha():return None
        return words[0][0]

    def question(self):
        self.authority()
        self.trace['asks'].append(self.answer)
        return self.answer

    def preview(self,card):
        self.interrupt_at('target')
        self.authority()
        n=(card[1]-1)//3
        if self.current!=n:self.move(n)
        matches=[x for x in self.view() if x[1]==card[0] and x[2]==card[1]]
        if len(matches)!=1:raise Hold('stale')
        slot,key,pos,count,identity,name=matches[0]
        if name and name.casefold()!=card[2].casefold():raise Hold('changed_name')
        x,y,w,h=self.locate(slot,key,False)
        self.authority()
        self.trace['steps'].append('input')
        self.p.mouse.click(x+w/2,y+h/2)
        return 'preview'

    def finish(self):
        # Independent end observer. Its reads are not available to the decision procedure.
        self.trace['activated_interrupt']=self.breakpoint
        self.trace['seen_doc'],self.trace['effects'],self.trace['banner']=self.p.evaluate('catalogue.audit()')
        self.trace['peer_ok']=(self.other.title()=='Palette' and
                               self.other.locator('#original').inner_text()=='An open draft')
        self.s.detach()
        self.ctx.close()
        return self.trace
