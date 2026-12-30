"""What the service needs from a place it acts in. Each adapter reads, acts and checks in its own application, and decides nothing.
Site:     find(words) -> items | bind_archive(operation) | open(item) -> bool | archive(item) -> (how, why) | archived(item) -> bool | close()
          how is delivered, partly delivered, not delivered or unknown. Only 'not delivered' means that nothing left.
Document: optional confirm_saved(reference) checks an earlier add without writing. Only True is evidence.
          A file that no application has open. desk.py has the same for one that is open in TextEdit or Notepad.
          add(reference) -> '' on proof, Signal.REFUSED before a write, Signal.PROMPT on an observed
          pending prompt. Other replies lack proof. It adds one line and never writes back what it read, so it cannot undo another program's edit.
"""
import json,os,time
import navigation
from dispatch import SinglePost
from archive_receipt import matches,valid
from save_evidence import Signal
from pathlib import Path
GUARD=Path(__file__).parent.parent/'fixes'/'guard.js'
class Site:
    def __init__(s,url):
        from playwright.sync_api import sync_playwright
        s.operation=None
        s.url=url;s.play=sync_playwright().start();s.browser=s.play.chromium.connect_over_cdp(os.environ['CUA_BROWSER'])
        # A foreground tab for verification alone can interrupt the person's typing.
        # Bind by the returned target ID even if another tab opens concurrently.
        ctx=s.browser.contexts[0]
        control=s.browser.new_browser_cdp_session()
        try:
            target=control.send('Target.createTarget',{'url':'about:blank','background':True})['targetId']
            deadline=time.monotonic()+8
            while True:
                for page in ctx.pages:
                    if page.url!='about:blank':continue
                    session=ctx.new_cdp_session(page)
                    try:found=session.send('Target.getTargetInfo')['targetInfo']['targetId']
                    finally:session.detach()
                    if found==target:
                        s.page=page
                        break
                else:
                    if time.monotonic()>=deadline:raise RuntimeError('background tab unavailable')
                    control.send('Target.getTargets')
                    time.sleep(.025)
                    continue
                break
        finally:control.detach()
        s.install_guard()
    def install_guard(s):
        s.release=None
        s.saw=[]
        # A tab of its own, held by its handle: which tab the person is looking at makes no difference.
        s.page.expose_binding('__guardSaw',lambda _,x:s.saw.append(json.loads(x)));s.page.add_init_script(path=str(GUARD));s.page.set_default_timeout(8000)
    def close(s):
        for f in(s.page.close,s.play.stop):
            try:f()
            except Exception:pass
    def find(s,words):
        s.page.goto(s.url);x=s.page.eval_on_selector_all('li[data-id]',"l=>l.map(e=>({id:e.dataset.id,name:e.querySelector('b').innerText,by:e.querySelector('i').innerText,ref:e.querySelector('code').innerText}))")
        return [i for i in x if all(w in (i['name']+' '+i['by']).lower() for w in words.lower().split())]
    def press(s,sel,between=lambda:None):
        s.page.evaluate('__guard.look()');how,why=s.go(sel,between)
        # Nothing of it arrived, and something else was at that point. The button may only have moved, so it is looked for once more. It must still mean the same.
        return s.go(sel) if how=='not delivered' and why=='something else is in its place' else (how,why)
    def go(s,sel,between=lambda:None):
        p=s.page;box=p.locator(sel).bounding_box();s.saw.clear();between()
        a=p.evaluate("s=>__guard.arm(s,__guard.seen(s))",sel)
        if a!='armed':return 'not delivered',a
        if sel=='#archive' and s.release is not None and s.release(False) is not True:
            p.evaluate('__guard.free()')
            return 'not delivered','host held the press'
        p.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2);p.mouse.down();p.mouse.up();p.wait_for_timeout(50)
        try:r=p.evaluate('window.__guard?__guard.free():null')
        except Exception:r=None
        r=r or (s.saw[-1] if s.saw else dict(how='unknown',why='the page went away'));return r['how'],r['why']
    def bind_release(s,fn):
        if not callable(fn) or s.release is not None:raise ValueError('invalid host gate')
        s.release=fn
    def bind_archive(s,operation):
        if not valid(operation):raise ValueError("invalid operation")
        s.operation=operation
    def open(s,item):
        s.page.goto(s.url);s.press(f"li[data-id='{item['id']}'] button");s.page.wait_for_url(f"**/r/{item['id']}");s.right(item)
        return s.page.locator('#state').inner_text()=='open'
    def right(s,item):
        x=s.page.evaluate("[document.querySelector('h1').innerText,document.querySelector('i').innerText,document.querySelector('code').innerText]")
        if x!=[item['name'],item['by'],item['ref']]:raise RuntimeError(f'the page shows {x}')
    def post_for(s,item):
        return SinglePost(s.url+'archive/'+item['id'],s.operation)
    def archive(s,item,between):
        s.right(item)
        if s.operation and s.page.locator('#state').inner_text()!='open':
            return 'not delivered','the report is no longer open'
        post=s.post_for(item)
        if s.operation is not None and s.release is None:
            return 'not delivered','host delivery check unavailable'
        post.release=s.release
        if os.environ.get('CUA_BROWSER_SENDS')!='1':
            s.page.route('**/*',post)
        result=s.press('#archive',between)
        end=time.monotonic()+6
        while post.pending and time.monotonic()<end:s.page.wait_for_timeout(20)
        if post.held and not post.pending and not post.error:
            return 'not delivered','host held the request'
        if post.error or post.pending or (post.attempted and result[0]=='not delivered'):
            return 'unknown','check the receiver before any further action'
        return result
    def archived(s,item):
        """Asks the site, on a fresh page. A late effect gets two seconds to show."""
        end=time.time()+2
        while True:
            s.page.goto(f"{s.url}r/{item['id']}");s.right(item)
            state=s.page.locator('#state')
            if state.inner_text()=='archived':
                return (s.operation is None or
                        matches('archived',state.get_attribute('data-operation'),s.operation))
            if time.time()>end:return False
            time.sleep(.2)
class Tab:
    """One browser tab for ordinary steps. It outlives the program that drives it."""
    # Derive the list and compare it again in the same page task as the invocation.
    LINKS="""args => {
        const links = [...document.querySelectorAll('main a[href],[role=main] a[href]')]
          .filter(e => e.offsetParent);
        const items = links.map(e => [e.href, e.innerText, e.getAttribute('aria-label'),
          e.target, e.hasAttribute('download'), e.getAttribute('aria-disabled'), e.title]);
        if (!args) return items;
        if (location.href !== args.page || JSON.stringify(items) !== JSON.stringify(args.items))
          throw new Error('results changed');
        const e = links[args.index];
        if (!e || (e.target && e.target !== '_self') || e.hasAttribute('download') ||
            e.getAttribute('aria-disabled') === 'true' || !['http:', 'https:'].includes(e.protocol))
          throw new Error('unsupported result');
        e.click();
    }"""
    def __init__(s,id,places,strict=False):
        s.places=places;s.attach(id,strict)
    def attach(s,id,strict=False):
        from playwright.sync_api import sync_playwright
        s.play=sync_playwright().start()
        try:
            s.browser=s.play.chromium.connect_over_cdp(os.environ['CUA_BROWSER'])
            k=s.browser.contexts[0]
            s.page=next((p for p in k.pages if s.name(p)==id),None) if id else None
            if not s.page and strict:raise navigation.Hold('the selected tab is gone')
            s.page=s.page or k.new_page();s.id=s.name(s.page);s.page.set_default_timeout(8000)
        except Exception:
            s.play.stop()
            raise
    def name(s,p):
        c=p.context.new_cdp_session(p)
        try:return c.send('Target.getTargetInfo')['targetInfo']['targetId']
        finally:c.detach()
    def close(s):s.play.stop() # the tab stays
    def entries(s):
        c=s.page.context.new_cdp_session(s.page)
        try:return c.send('Page.getNavigationHistory')
        finally:c.detach()
    def reattach_after_history(s):
        s.play.stop()
        try:s.attach(s.id,strict=True)
        except navigation.Hold as e:raise RuntimeError('lost tab after navigation') from e
    def history(s,by,route=None,release=None):
        """Use browser history IDs, including when the browser restores a cached page."""
        c=s.page.context.new_cdp_session(s.page)
        try:
            h=c.send('Page.getNavigationHistory');i=h['currentIndex']+by
            if route is not None:navigation.check(route,s.name(s.page),h)
            if not 0<=i<len(h['entries']) or h['entries'][i]['url']=='about:blank':raise RuntimeError('no such page')
            want=h['entries'][i]['url']
            if route is not None:
                if release is None:raise navigation.Hold('missing correction release')
                release()
            c.send('Page.navigateToHistoryEntry',dict(entryId=h['entries'][i]['id']))
            end=time.time()+8
            while c.send('Page.getNavigationHistory')['currentIndex']!=i:
                if time.time()>end:raise RuntimeError('the browser did not go there')
                time.sleep(.03)
        finally:c.detach()
        s.reattach_after_history()
        s.page.wait_for_load_state('domcontentloaded')
        if s.page.url!=want:raise RuntimeError('unexpected history destination')
        return want
    def do(s,step,route=None,release=None):
        """Only a bound correction can supply a route."""
        v,a=step[0],(step[1:]+[None])[0];p=s.page
        if route is not None and v not in ('back','click'):raise RuntimeError('unexpected correction')
        if v=='open_browser':return ''
        if v=='go':h,_,rest=a.partition('/');p.goto(s.places.get(h,f'https://{h}')+('/'+rest if rest else ''),wait_until='domcontentloaded');return p.url
        if v=='search':
            b=p.locator('input[type=search],[role=searchbox],input[name=q]')
            if b.count()!=1:raise RuntimeError(f'{b.count()} search boxes here')
            b.fill(a)
            with p.expect_navigation(wait_until='domcontentloaded'):b.press('Enter')
            return p.url
        if v=='click':
            before=s.entries()
            options=p.evaluate(s.LINKS,None)
            if route is not None:navigation.check(route,s.name(p),before,options)
            n=len(options);i=n if a==-1 else a
            if not 1<=i<=n:raise navigation.Hold(f'there are {n} here')
            url=before['entries'][before['currentIndex']]['url']
            if route is not None:
                if release is None:raise navigation.Hold('missing correction release')
                release()
            with p.expect_navigation(wait_until='domcontentloaded'):
                p.evaluate(s.LINKS,dict(page=url,items=options,index=i-1))
            at=p.url
            if at!=options[i-1][0]:raise RuntimeError('unexpected result destination')
            route=navigation.receipt(s.name(p),before,s.entries(),options,i,at)
            return json.dumps(dict(picked=i,of=n,at=at,route=route))
        if v=='reload':p.reload(wait_until='domcontentloaded');return p.url
        if v in('back','forward'):return s.history(-1 if v=='back' else 1,route,release)
        if v=='scroll':p.mouse.wheel(0,600 if a=='down' else -600);return ''
        if v=='new_tab':s.page=p.context.new_page();s.page.set_default_timeout(8000);s.id=s.name(s.page);return ''
        raise RuntimeError(f'{v} is not known')
def document(path,base):
    if os.environ.get('CUA_DESK')!='1':
        import sys
        if sys.platform=='linux':
            if os.environ.get('CUA_QT_FIXTURE'):
                return FixtureDocument(path,base)
            return LockedDocument(path,base)
        return Document(path,base)
    from desk import AppDocument;return AppDocument(path,base)
class Document:
    """Generic closed-file route. Requires a digest from the original observation."""
    save_profile='closed-content-v2'
    def __init__(self,path,base):
        self.path=path
        self.base=base
        self.expected=None

    def confirm_saved(self,ref):
        if self.expected is None or self.expected[0]!=ref:return False
        try:
            with open(self.path,'rb') as f:
                st=os.fstat(f.fileno())
                return (os.path.samestat(st,self.expected[1]) and
                        f.read()==self.expected[2] and os.path.samestat(st,os.lstat(self.path)))
        except OSError:return False

    def add(self,ref):
        import hashlib,stat
        self.expected=None
        if not line_reference(ref) or '\x00' in ref or not self.base:return Signal.REFUSED
        writing=False
        try:
            prior=os.lstat(self.path)
            if not stat.S_ISREG(prior.st_mode) or not prior.st_ino:return Signal.REFUSED
            with open(self.path,'a+b',buffering=0,opener=self._existing) as f:
                st=os.fstat(f.fileno())
                if not os.path.samestat(prior,st):return Signal.REFUSED
                f.seek(0)
                original=f.read()
                if hashlib.sha256(original).hexdigest()!=self.base:return Signal.REFUSED
                count=original.decode('utf8').splitlines().count(ref)
                if count>1 or not os.path.samestat(st,os.lstat(self.path)):return Signal.REFUSED
                suffix=b''
                if not count:
                    suffix=(b'' if not original or original.endswith(b'\n') else b'\n')+ref.encode()+b'\n'
                    writing=True
                    if f.write(suffix)!=len(suffix):return 'unconfirmed short append'
                    os.fsync(f.fileno())
                self.expected=(ref,st,original+suffix)
            return '' if self.confirm_saved(ref) else 'file changed during append'
        except (OSError,UnicodeError):
            return 'unconfirmed append' if writing else Signal.REFUSED

    @staticmethod
    def _existing(path,flags):
        return os.open(path,(flags & ~os.O_CREAT)|getattr(os,'O_NOFOLLOW',0))

def line_reference(ref):
    return type(ref) is str and bool(ref.strip()) and ref.splitlines()==[ref]


class LockedDocument:
    """Linux closed-file route. flock coordinates only with cooperating writers."""
    save_profile="linux-closed-v1"
    def __init__(self, path, base):
        self.path = path
        self.base = base

    def confirm_saved(self, ref):
        """Check a prior effect on the same cooperating file, without opening for write."""
        import fcntl
        import stat
        from desk import identity
        if not self.base.startswith('file:') or not line_reference(ref):
            return False
        flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
        try:
            with os.fdopen(os.open(self.path, flags), 'rb', buffering=0) as f:
                fd=f.fileno()
                st=os.fstat(fd)
                if not stat.S_ISREG(st.st_mode) or identity(st)!=self.base:
                    return False
                fcntl.flock(fd,fcntl.LOCK_SH|fcntl.LOCK_NB)
                return (f.read().decode().splitlines().count(ref)==1 and
                        identity(os.lstat(self.path))==self.base)
        except (OSError, UnicodeError):
            return False

    def add(self, ref):
        import fcntl
        import stat
        from desk import identity
        if not self.base.startswith('file:') or not line_reference(ref):
            return Signal.REFUSED
        writing = False
        try:
            flags = os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK
            with os.fdopen(os.open(self.path, flags), 'r+b', buffering=0) as f:
                fd = f.fileno()
                st = os.fstat(fd)
                if not stat.S_ISREG(st.st_mode) or identity(st) != self.base:
                    return Signal.REFUSED
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                text = f.read().decode()
                if identity(os.lstat(self.path)) != self.base:
                    return Signal.REFUSED
                copies=text.splitlines().count(ref)
                if copies:
                    return '' if copies==1 else Signal.REFUSED
                line = (('' if not text or text.endswith('\n') else '\n') + ref + '\n').encode()
                writing = True
                if f.write(line) != len(line):
                    return 'short write, inspect the document'
                os.fsync(fd)
                f.seek(0)
                if f.read().decode().splitlines().count(ref) != 1 or identity(os.lstat(self.path)) != self.base:
                    return 'save unconfirmed, inspect the original file'
                return ''
        except (OSError, UnicodeError) as exc:
            if not writing:
                return Signal.REFUSED
            return f'save unconfirmed ({type(exc).__name__})'

class PartialSave(Exception):
    """The file was verified but the live document was not."""

class FixtureDocument(LockedDocument):
    """Opt-in lab adapter. The host starts an editor in the same disposable directory."""
    save_profile="linux-editor-v1"
    def confirm_saved(self, ref):
        """Disk evidence alone does not settle a live editor. Never request a merge here."""
        import socket
        folder=Path(os.environ['CUA_QT_FIXTURE'])
        if Path(self.path)!=folder/'notes':return False
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                sock.settimeout(5)
                sock.connect(str(folder/'editor.sock'))
                with sock.makefile('rwb') as io:
                    return self.confirm_live(io,ref)
        except OSError:
            return False

    def confirm_live(self,io,ref):
        io.write((json.dumps(['check',ref])+'\n').encode())
        io.flush()
        return io.readline(80)==b'present\n' and super().confirm_saved(ref)

    def add(self, ref):
        import socket
        folder=Path(os.environ['CUA_QT_FIXTURE'])
        if Path(self.path)!=folder/'notes' or not line_reference(ref):return Signal.REFUSED
        saved=False
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                sock.settimeout(5)
                sock.connect(str(folder/'editor.sock'))
                with sock.makefile('rwb') as io:
                    def ask(action):
                        io.write((json.dumps([action,ref])+'\n').encode())
                        io.flush()
                        return io.readline(80)
                    check=ask('check')
                    if check==b'present\n':
                        from desk import seen
                        if seen(self.path)==self.base and Path(self.path).read_text().splitlines().count(ref)==1:
                            return ''
                        return 'file identity or contents changed'
                    if check!=b'ready\n':return Signal.REFUSED
                    why=super().add(ref)
                    if why:return why
                    saved=True
                    if ask('merge')==b'verified\n':return ''
        except OSError:
            pass
        if saved:raise PartialSave('file updated, live editor unconfirmed')
        return 'editor unavailable'
