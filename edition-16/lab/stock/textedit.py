"""TextEdit through Accessibility. One process holds every document, and Save belongs to whichever window is main.

So the save has a step no other route here needs: bring the window forward, see that it is main, press the menu item.
Another window can become main between the last two. The lab has a seam exactly there (at_press).
"""
import os,signal,subprocess as sp,time,urllib.parse
from pathlib import Path
import ApplicationServices as A
from device import Hold,NotStarted
from stock import file_state,sha
class Hung(Exception):pass
KEEP={}   # Live element handles. A record names one by number, so it cannot outlive this process.
def get(e,a):
    err,v=A.AXUIElementCopyAttributeValue(e,a,None)
    if err==0:return v
    if err in (-25212,-25205):return None   # No value, or no such attribute.
    if err==-25204:raise Hung               # The application did not answer in time.
    raise Hold('lifetime')                  # The element is gone, or the call failed for another reason.
def put(e,a,v):return A.AXUIElementSetAttributeValue(e,a,v)
def act(e,a):return A.AXUIElementPerformAction(e,a)
def pid():
    out=sp.run(['pgrep','-x','TextEdit'],capture_output=True,text=True).stdout.split()
    return int(out[0]) if out else None
def started(p):return sp.run(['ps','-o','lstart=','-p',str(p)],capture_output=True,text=True).stdout.strip()
def app(p):
    e=A.AXUIElementCreateApplication(p)
    A.AXUIElementSetMessagingTimeout(e,1.5)
    return e
def path(w):
    u=get(w,'AXDocument')
    return os.path.realpath(urllib.parse.unquote(urllib.parse.urlparse(u).path)) if u else None
def find(e,role,depth=6):
    if get(e,'AXRole')==role:return e
    if depth:
        for c in get(e,'AXChildren') or []:
            if x:=find(c,role,depth-1):return x
def text_of(w):
    t=find(w,'AXTextArea')
    if t is None:raise Hold('lifetime')
    return get(t,'AXValue') or ''
def item(e,menu,title):
    for m in get(get(e,'AXMenuBar'),'AXChildren'):
        if get(m,'AXTitle')==menu:
            for i in get(get(m,'AXChildren')[0],'AXChildren'):
                if get(i,'AXTitle')==title:return i
class TextEdit:
    name='textedit'
    at_press=staticmethod(lambda:None)
    def window(self,r):
        """The recorded window, only if the application still lists it. A background tab is not listed, so it holds."""
        if pid()!=r['pid'] or started(r['pid'])!=r['started']:raise Hold('lifetime')
        try:hits=[w for w in get(app(r['pid']),'AXWindows') or [] if w==KEEP.get(r['window'])]
        except Hung:raise Hold('busy')
        if len(hits)!=1:raise Hold('not_shown')
        return hits[0]
    def look(self,r):
        w=self.window(r)
        try:
            t,p=text_of(w),path(w)
            sheet=any(get(c,'AXRole')=='AXSheet' for c in get(w,'AXChildren') or [])
            # The application gives no reliable "edited" flag here. Different bytes on disk mean unsaved, for plain UTF-8 text.
            return dict(instance=r['instance'],path=p,text=t,modified=file_state(p)['digest']!=sha(t.encode()) if p else True,blocked=sheet)
        except Hung:raise Hold('busy')
    def ready(self,r):
        """Bring the window forward and wait until the application itself says it is main."""
        e,w=app(r['pid']),self.window(r)
        try:
            put(e,'AXFrontmost',True)
            act(w,'AXRaise')
            put(w,'AXMain',True)
            end=time.monotonic()+1
            while get(e,'AXMainWindow')!=w or path(w)!=r['path']:
                if time.monotonic()>end:return None
                time.sleep(.01)
            return item(e,'File','Save')
        except Hung:return None
    def send(self,r,seconds):
        save=self.ready(r)
        if save is None:raise NotStarted   # Nothing was pressed.
        self.at_press()
        act(save,'AXPress')
class Front(TextEdit):
    """Control. Presses Save without looking at which window is main."""
    def send(self,r,seconds):act(item(app(r['pid']),'File','Save'),'AXPress')
class Host:
    controls=dict(front_window=Front)
    def __init__(self,folder,arm='guarded'):
        self.stop()
        auto='autosave' in arm
        for k,v in dict(NSQuitAlwaysKeepsWindows='false',ApplePersistence='true' if auto else 'false').items():sp.run(['defaults','write','com.apple.TextEdit',k,'-bool',v],check=True)
        sp.run(['defaults','write','com.apple.TextEdit','RichText','-int','0'],check=True)
        self.dir,self.path,self.w=folder,{},{}
        for n,s in (('a','one'),('b','two')):
            (folder/n).mkdir()
            self.path[n]=folder/n/'same.txt'
            self.path[n].write_bytes(s.encode())
            self.launch(n)
    def stop(self):
        p=pid()
        if p:
            os.kill(p,signal.SIGKILL)
            while pid()==p:time.sleep(.05)
    def launch(self,n):
        sp.run(['open','-a','TextEdit',str(self.path[n])],check=True)
        end=time.monotonic()+20
        while time.monotonic()<end:
            try:
                p=pid()
                hit=[w for w in get(app(p),'AXWindows') or [] if path(w)==str(self.path[n]) and find(w,'AXTextArea') is not None] if p else []
                if hit:break
            except (Hung,Hold):pass
            time.sleep(.1)
        else:raise RuntimeError('no window')
        self.w[n]=hit[0]
        time.sleep(.3)
    def edit(self,n,s):
        t=find(self.w[n],'AXTextArea')
        err=put(t,'AXValue',s)
        end=time.monotonic()+2
        while get(t,'AXValue')!=s:
            if err or time.monotonic()>end:raise RuntimeError(f'could not edit {err}')
            time.sleep(.02)
    def bind(self,n):
        k=len(KEEP)+1
        KEEP[k]=self.w[n]
        t,p=text_of(self.w[n]),pid()
        r=dict(window=k,pid=p,started=started(p),path=str(self.path[n]),draft=sha(t.encode()),expected=sha(t.encode()),before=file_state(self.path[n]))
        return dict(r,instance=f"{p}:{r['started']}:{k}")
    def front(self,n):
        e=app(pid())
        put(e,'AXFrontmost',True)
        act(self.w[n],'AXRaise')
        put(self.w[n],'AXMain',True)
        time.sleep(.3)
        return get(e,'AXMainWindow')==self.w[n]
    def text(self,n):
        try:return text_of(self.w[n])
        except (Hung,Hold):return None
    def close_document(self,n):
        w=self.w[n]
        act(get(w,'AXCloseButton'),'AXPress')
        end=time.monotonic()+5
        while time.monotonic()<end:
            try:sheet=find(w,'AXSheet',1)
            except Hold:return
            if sheet is not None:
                for b in get(sheet,'AXChildren') or []:
                    if get(b,'AXTitle') in ('Delete','Don’t Save',"Don't Save",'Revert Changes'):act(b,'AXPress')
            if w not in (get(app(pid()),'AXWindows') or []):return
            time.sleep(.2)
        raise RuntimeError('did not close')
    def modal(self,n):
        self.front(n)
        act(item(app(pid()),'File','Print…'),'AXPress')
        time.sleep(1.5)
        return find(self.w[n],'AXSheet',1) is not None
    def freeze(self,n,on):os.kill(pid(),signal.SIGSTOP if on else signal.SIGCONT)
    def close(self):
        p=pid()
        if p:os.kill(p,signal.SIGCONT)
        self.stop()
    # Cases only this application needs. Each gets (host, app, driver, which, other).
    def merge(self):
        act(item(app(pid()),'Window','Merge All Windows'),'AXPress')
        time.sleep(1)
        e=app(pid())
        listed=get(e,'AXWindows') or []
        return dict(listed=len(listed),tabs=len(get(find(listed[0],'AXTabGroup'),'AXTabs') or get(find(listed[0],'AXTabGroup'),'AXChildren') or []) if listed and find(listed[0],'AXTabGroup') is not None else 0,main=path(get(e,'AXMainWindow')))
    def tab(self):
        """Press the tab that is not selected."""
        g=find(get(app(pid()),'AXMainWindow'),'AXTabGroup')
        for t in get(g,'AXChildren') or []:
            try:on=bool(get(t,'AXValue'))
            except Hold:on=False   # A tab that is not selected gives an error here instead of a value.
            if get(t,'AXRole')=='AXRadioButton' and not on:
                act(t,'AXPress')
                time.sleep(.3)
                return path(get(app(pid()),'AXMainWindow'))
    def show(self,n):
        for _ in range(2):
            if path(get(app(pid()),'AXMainWindow'))==str(self.path[n]):return True
            self.tab()
        return path(get(app(pid()),'AXMainWindow'))==str(self.path[n])
def tabs_target_shown(h,a,d,which,other,row):row.update(group=h.merge(),front_ok=h.show(which))
def tabs_other_shown(h,a,d,which,other,row):row.update(group=h.merge(),front_ok=h.show(other))
def gap_press_window(h,a,d,which,other,row):a.at_press=lambda:row.update(front_ok=h.front(other))
def gap_press_tab(h,a,d,which,other,row):
    tabs_target_shown(h,a,d,which,other,row)
    a.at_press=lambda:row.update(switched=h.show(other))
Host.extra=dict(tabs_target_shown=tabs_target_shown,tabs_other_shown=tabs_other_shown,gap_press_window=gap_press_window,gap_press_tab=gap_press_tab)
Host.must_hold=('tabs_other_shown',)
Host.plan=[(c,'guarded') for c in Host.extra]+[('no_command','guarded'),('no_command','guarded_autosave'),('plain','guarded_autosave'),('edited','guarded_autosave')]
