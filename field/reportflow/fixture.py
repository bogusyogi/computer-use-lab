"""A rendered, wholly offline report site. Only fictional report receipts live here."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'journey'))
from adapters import Site
from dispatch import SinglePost
from archive_receipt import Receiver, valid

URL='https://catalogue.invalid/'
TITLE='Northwind quarterly report'
ITEMS=[dict(id='r17',name=TITLE,by='Sales team',ref='NW-2041'),
       dict(id='r18',name=TITLE,by='Finance team',ref='NW-2042')]
ROWS={x['id']:x for x in ITEMS}


def window(page):
    s=page.context.new_cdp_session(page)
    try:return s.send('Browser.getWindowForTarget')['windowId']
    finally:s.detach()


class Intercept(SinglePost):
    def __init__(self,lab,item,operation):
        super().__init__(URL+'archive/'+item['id'],operation)
        self.lab=lab
        self.target=item['id']

    def __call__(self,route):
        if route.request.method=='GET':
            return self.lab.respond(route)
        self.lab.trace['requests']+=1
        self.lab.event('before_submit')
        return super().__call__(route)

    def forward(self,route):
        f=self.lab
        if self.target not in ROWS or not valid(self.operation):
            raise ValueError('invalid report identity')
        f.event('released_archive')
        accepted=f.receiver.submit(self.target,self.operation)
        f.trace['submitted'].append([self.target,accepted,self.operation==f.expected])
        f.event('after_submit')
        if f.case=='lost_reply':
            return route.abort()
        return route.fulfill(status=200 if accepted else 409,body='recorded' if accepted else 'held')


class Owned(Site):
    """Only substitute owned transport. Site.open, press, go, right and archived are inherited."""
    def __init__(self,lab):
        self.operation=None
        self.url=URL
        self.lab=lab
        self.page=lab.ctx.new_page()
        self.install_guard()
        self.page.set_default_timeout(4500)
        self.page.on('framenavigated',self.visited)

    def visited(self,frame):
        if frame==self.page.main_frame:
            assert frame.url.startswith(URL)
            self.lab.trace['views'].append(frame.url[len(URL):])

    def post_for(self,item):
        return Intercept(self.lab,item,self.operation)

    def close(self):
        self.page.close()


class Catalogue:
    def __init__(self,browser,trace,intervene):
        self.ctx=browser.new_context(service_workers='block')
        self.ctx.set_offline(True)
        self.ctx.route('**/*',self.respond)
        self.case=trace['case']
        self.trace=trace
        self.event=intervene
        self.receiver=Receiver()
        self.expected=None
        self.site=None
        trace.update(views=[],peer_views=[],requests=0,submitted=[],rejected=0,paired=[],presses=[])
        self.peer=self.ctx.new_page()
        self.peer.on('framenavigated',self.peer_visit)
        self.peer.goto(URL+'r/r17')

    def peer_visit(self,frame):
        if frame==self.peer.main_frame:
            self.trace['peer_views'].append(frame.url[len(URL):] if frame.url.startswith(URL) else 'unexpected')

    def respond(self,route):
        r=route.request
        if r.method=='GET' and r.resource_type=='document' and r.url in (URL,URL+'r/r17',URL+'r/r18'):
            if r.url==URL:
                buttons=''.join(f"""<li data-id="{x['id']}"><b>{x['name']}</b>
                  <i>{x['by']}</i> <code>{x['ref']}</code>
                  <button onclick="location.href='/r/{x['id']}'">Open</button></li>""" for x in ITEMS)
                body='<title>Reports</title><ul>'+buttons+'</ul>'
            else:
                item=ROWS[r.url.split('/')[-1]]
                status,ident=self.receiver.inspect(item['id'])
                body=f"""<title>{TITLE}</title><h1>{TITLE}</h1>
                  <i>{item['by']}</i> <code>{item['ref']}</code>
                  <p id=state data-operation="{ident}">{status}</p>
                  <button id=archive style="height:40px;width:140px">Archive</button>
                  <script>
                  const a=document.querySelector('#archive'), line=document.querySelector('#state');
                  let presses=0;
                  a.onclick=()=>fetch('/archive/{item['id']}?press='+(++presses)+'-'+performance.timeOrigin,
                      {{method:'POST'}}).then(r=>line.textContent=r.ok?'archived':'held',()=>line.textContent='unknown');
                  </script>"""
            return route.fulfill(content_type='text/html',body='<!doctype html>'+body)
        self.trace['rejected']+=1
        return route.abort()

    def enter(self):
        assert self.site is None
        self.site=Owned(self)

    def leave(self):
        if self.site:
            self.site.close()
            self.site=None

    def between(self):
        target=self.site.page
        self.trace['paired'].append([target!=self.peer,target.title()==self.peer.title(),window(target)==window(self.peer)])
        if self.case=='peer_front':
            self.peer.bring_to_front()
        elif self.case=='meaning_changed':
            target.evaluate("""() => document.querySelector('#archive').addEventListener('pointermove', () =>
                              document.querySelector('h1').textContent='December summary', {once:true})""")
        self.event('pressing')

    def ask(self,op,arg):
        if op=='enter' and arg==URL:return self.enter()
        if op=='leave' and arg is None:return self.leave()
        if not self.site:raise ValueError('unbound renderer')
        if op=='find' and arg=='Northwind':return self.site.find(arg)
        if op=='bind' and arg==self.expected:return self.site.bind_archive(arg)
        if arg not in ITEMS:raise ValueError('unrecognised report request')
        if op=='open':return self.site.open(arg)
        if op=='archived':return self.site.archived(arg)
        if op=='archive':
            answer=self.site.archive(arg,self.between)
            self.trace['presses'].append(list(answer))
            return answer
        raise ValueError(op)

    def close(self):
        self.leave()
        self.trace['peer_ok']=(self.peer.url==URL+'r/r17' and self.peer.locator('code').inner_text()=='NW-2041'
            and self.peer.locator('#state').inner_text()=='open' and self.trace['peer_views']==['r/r17'])
        self.ctx.close()
