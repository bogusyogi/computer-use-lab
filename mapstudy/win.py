"""Map or recipe, on a disposable GitHub Windows runner. Arms, checks and bar: PLAN.md. Targets: targets.json.
  python win.py task OUT TARGETS APP TASK open|restart|stale REPS
  python win.py closed OUT TARGETS REPS
  python win.py idle OUT TARGETS APP
  python win.py exposure OUT TARGETS REPS      (Electron: default against --force-renderer-accessibility)
"""
import ctypes,json,os,random,re,shutil,struct,subprocess,sys,tempfile,threading,time,winreg
from ctypes import wintypes
from pathlib import Path
import comtypes,comtypes.client,psutil
comtypes.client.GetModule('UIAutomationCore.dll')
from comtypes.gen import UIAutomationClient as U

u=ctypes.windll.user32;u.GetForegroundWindow.restype=wintypes.HWND
u.SendMessageTimeoutW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,ctypes.c_void_p,wintypes.UINT,wintypes.UINT,ctypes.c_void_p]
u.GetMenu.restype=u.GetSubMenu.restype=ctypes.c_void_p;u.GetMenu.argtypes=[wintypes.HWND];u.GetSubMenu.argtypes=[ctypes.c_void_p,ctypes.c_int]
u.GetMenuItemCount.argtypes=[ctypes.c_void_p];u.GetMenuItemID.argtypes=[ctypes.c_void_p,ctypes.c_int];u.GetMenuStringW.argtypes=[ctypes.c_void_p,wintypes.UINT,wintypes.LPWSTR,ctypes.c_int,wintypes.UINT]
now=lambda:1000*time.perf_counter()
def nap(ms):time.sleep(ms/1000)

# ---------------------------------------------------------------- windows of a process
EnumProc=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
def top_windows():
    out=[]
    def f(h,_):
        if u.IsWindowVisible(h):out.append(h)
        return True
    u.EnumWindows(EnumProc(f),0);return out
def pid_of(h):
    p=wintypes.DWORD();u.GetWindowThreadProcessId(h,ctypes.byref(p));return p.value
def class_of(h):
    b=ctypes.create_unicode_buffer(256);u.GetClassNameW(h,b,256);return b.value
def text_of(h):
    b=ctypes.create_unicode_buffer(1024);r=ctypes.c_size_t()
    u.SendMessageTimeoutW(h,0x000D,1024,ctypes.cast(b,ctypes.c_void_p),2,500,ctypes.byref(r));return b.value
def children(h):
    out=[]
    def f(c,_):out.append(c);return True
    u.EnumChildWindows(h,EnumProc(f),0);return out

# ---------------------------------------------------------------- UI Automation
NAME,TYPE,CANEXPAND,EXPANDED=30005,30003,30028,30070
# Button, CheckBox, ComboBox, Hyperlink, ListItem, MenuItem, RadioButton, TabItem, SplitButton
ACTIONABLE={50000,50002,50003,50005,50007,50011,50013,50019,50031}
OPENABLE={50000,50003,50011,50031}
class Uia:
    def __init__(self):
        self.ua=comtypes.client.CreateObject('{e22ad333-b25f-460c-83d0-0581107395c9}',interface=U.IUIAutomation2)
        self.ua.AutoSetFocus=False
        self.cache=self.ua.CreateCacheRequest()
        for p in(NAME,TYPE,CANEXPAND,EXPANDED):self.cache.AddProperty(p)
        self.all=self.ua.CreateTrueCondition();self.calls=0
    def window(self,h):
        self.calls+=1
        try:return self.ua.ElementFromHandleBuildCache(h,self.cache)
        except Exception:return None
    def find(self,e,scope):
        self.calls+=1
        try:
            a=e.FindAllBuildCache(scope,self.all,self.cache);return [a.GetElement(i) for i in range(a.Length)]
        except Exception:return []
    def kids(self,e):return self.find(e,U.TreeScope_Children)
    def below(self,e):return self.find(e,U.TreeScope_Descendants)
def norm(s):return (s or '').split('\t')[0].replace('&','').replace('...','…').strip().lower()
def matches(n,wanted):return any(norm(w)==norm(n) for w in wanted)
def prop(e,p):
    try:return e.GetCachedPropertyValue(p)
    except Exception:return None
def live_name(e):
    try:return e.CurrentName
    except Exception:return ''
def pattern(e,i,iface):
    try:
        p=e.GetCurrentPattern(i);return p.QueryInterface(iface) if p else None
    except Exception:return None
def press(e):
    for i,iface,method in((10000,U.IUIAutomationInvokePattern,'Invoke'),(10015,U.IUIAutomationTogglePattern,'Toggle'),
                          (10010,U.IUIAutomationSelectionItemPattern,'Select'),(10018,U.IUIAutomationLegacyIAccessiblePattern,'DoDefaultAction'),
                          (10005,U.IUIAutomationExpandCollapsePattern,'Expand')):
        p=pattern(e,i,iface)
        if p:
            try:getattr(p,method)();return True
            except Exception:return False
    return False
def expand(e,open_=True):
    p=pattern(e,10005,U.IUIAutomationExpandCollapsePattern)
    if not p:return False
    try:
        (p.Expand if open_ else p.Collapse)();return True
    except Exception:return False
def closed(e):
    p=pattern(e,10005,U.IUIAutomationExpandCollapsePattern)
    try:return bool(p) and p.CurrentExpandCollapseState==0
    except Exception:return False
def openable(e):return prop(e,TYPE) in OPENABLE and bool(prop(e,CANEXPAND)) and prop(e,EXPANDED)==0 and norm(prop(e,NAME))!='system'

# ---------------------------------------------------------------- the applications
TEMP=Path(tempfile.gettempdir())/'mapstudy'
BMP=TEMP/'pic.bmp';RTF=TEMP/'doc.rtf';STATE=TEMP/'state.json'
RTF0=rb'{\rtf1\ansi{\fonttbl{\f0 Calibri;}}\f0\fs22 alpha beta\par}'
QUAD=((255,0,0),(0,255,0),(0,0,255),(255,255,255))   # top left, top right, bottom left, bottom right
def write_bmp(path,w=200,h=160):
    row=bytearray();data=bytearray()
    for y in range(h-1,-1,-1):   # stored bottom row first
        row=bytearray()
        for x in range(w):r,g,b=QUAD[(2 if y>=h//2 else 0)+(1 if x>=w//2 else 0)];row+=bytes((b,g,r))
        data+=row+bytes((-len(row))%4)
    path.write_bytes(b'BM'+struct.pack('<IHHI',54+len(data),0,0,54)+struct.pack('<IiiHHIIiiII',40,w,h,1,24,0,len(data),2835,2835,0,0)+data)
def quadrants(path):
    d=path.read_bytes();off=struct.unpack_from('<I',d,10)[0];w,h=struct.unpack_from('<ii',d,18);bpp=struct.unpack_from('<H',d,28)[0];n=bpp//8;stride=(w*n+3)//4*4
    def at(x,y):
        o=off+(h-1-y if h>0 else y)*stride+x*n;return (d[o+2],d[o+1],d[o])
    return tuple(at(x,y) for x,y in((w//4,abs(h)//4),(3*w//4,abs(h)//4),(w//4,3*abs(h)//4),(3*w//4,3*abs(h)//4)))
def reg(path,name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as k:return winreg.QueryValueEx(k,name)[0]
    except OSError:return None
def quiet(*a):subprocess.run(list(a),capture_output=True)
PF=os.environ.get('ProgramFiles',r'C:\Program Files');SYS=os.environ.get('SystemRoot',r'C:\Windows')+r'\System32'
APPS={'calc':(lambda:[SYS+r'\calc.exe'],'CalcFrame',('win32calc.exe','calc.exe')),
      'paint':(lambda:[SYS+r'\mspaint.exe',str(BMP)],'MSPaintApp',('mspaint.exe',)),
      'wordpad':(lambda:[PF+r'\Windows NT\Accessories\wordpad.exe',str(RTF)],'WordPadClass',('wordpad.exe',)),
      'sevenzip':(lambda:[PF+r'\7-Zip\7zFM.exe'],None,('7zFM.exe',)),
      'fixture':(None,'Chrome_WidgetWin_1',('electron.exe',))}
class Target:
    def __init__(self,key,spec):
        self.key=key;self.tasks=spec['tasks'];self.stale=spec['stale'];self.web=key=='fixture';self.proc=None;self.hwnd=None
    def kill(self):
        for n in APPS[self.key][2]+('notepad.exe',):quiet('taskkill','/f','/t','/im',n)
        end=now()+5000
        while now()<end and any(p.info['name'] and p.info['name'].lower() in [x.lower() for x in APPS[self.key][2]] for p in psutil.process_iter(['name'])):nap(50)
    def reset(self,task,rep):
        TEMP.mkdir(exist_ok=True)
        if self.key=='calc':quiet('reg','delete',r'HKCU\Software\Microsoft\Calc','/f')
        elif self.key=='paint':write_bmp(BMP)
        elif self.key=='wordpad':RTF.write_bytes(RTF0)
        elif self.key=='sevenzip':
            quiet('reg','delete',r'HKCU\Software\7-Zip\FM','/f');quiet('reg','add',r'HKCU\Software\7-Zip\FM','/v','ListMode','/t','REG_DWORD','/d','771','/f')
        else:STATE.write_text('{"effects":[]}')
    def version(self):
        cmd=APPS[self.key][0]
        if not cmd:return 'fixture-1'
        p=cmd()[0]
        try:return subprocess.run(['powershell','-NoProfile','-Command',f"(Get-Item '{p}').VersionInfo.FileVersion"],capture_output=True,text=True,timeout=30).stdout.strip()
        except Exception:return '?'
    def start(self,version=1,expose=True):
        names=[x.lower() for x in APPS[self.key][2]];cls=APPS[self.key][1]
        cmd=[os.environ['ELECTRON'],os.environ['ELECTRON_APP'],f'--build={version}',f'--state={STATE}']+(['--expose'] if expose else []) if self.web else APPS[self.key][0]()
        before=set(top_windows())
        try:self.proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except OSError:return False
        end=now()+30000
        while now()<end:
            for h in top_windows():
                if h in before:continue
                try:name=psutil.Process(pid_of(h)).name().lower()
                except Exception:continue
                if name in names and (cls is None or class_of(h)==cls) and u.GetWindowTextLengthW(h)>0:
                    self.hwnd=h;self.pid=pid_of(h);u.SetWindowPos(h,0,0,0,1000,720,0x0010|0x0004);nap(2500 if self.web else 1200);return True
            nap(100)
        return False
    def windows(self):
        mine=[h for h in top_windows() if pid_of(h)==self.pid]
        return ([self.hwnd] if self.hwnd in mine else [])+[h for h in mine if h!=self.hwnd]
    def menu_command(self,title):
        """The harness's own way into a classic menu, used only to arrange a changed layout."""
        bar=u.GetMenu(self.hwnd)
        for i in range(u.GetMenuItemCount(bar) if bar else 0):
            sub=u.GetSubMenu(bar,i)
            for j in range(u.GetMenuItemCount(sub) if sub else 0):
                b=ctypes.create_unicode_buffer(128);u.GetMenuStringW(sub,j,b,128,0x400)
                if norm(b.value)==norm(title):u.PostMessageW(self.hwnd,0x0111,u.GetMenuItemID(sub,j),0);nap(800);return True
        return False
    def close(self):
        u.PostMessageW(self.hwnd,0x0010,0,0)
        try:psutil.Process(self.pid).wait(5)
        except Exception:pass
    def state(self,task):
        """'done', 'unchanged' or 'wrong: …', from the application's own file, saved settings or window."""
        k=self.key
        if k=='calc':
            kids=children(self.hwnd)
            if task=='mode':
                on=any(u.IsWindowVisible(c) and norm(text_of(c))=='hex' for c in kids)
                return 'done' if on else 'unchanged'
            shown={u.GetDlgCtrlID(c):text_of(c).strip() for c in kids if class_of(c)=='Static'}
            v=shown.get(150,'');want='15' if task=='sum' else '54'
            return 'done' if v==want else 'unchanged' if v in('0','') else f'wrong: result box reads {v!r} of {shown}'
        if k=='paint':
            try:q=quadrants(BMP)
            except Exception:return 'unchanged'
            want=(QUAD[2],QUAD[3],QUAD[0],QUAD[1]) if task=='flip' else (QUAD[3],QUAD[2],QUAD[1],QUAD[0])
            return 'done' if q==want else 'unchanged' if q==QUAD else f'wrong: corners {q}'
        if k=='wordpad':
            t=RTF.read_bytes()
            if t==RTF0:return 'unchanged'
            b=bool(re.search(rb'\\b(?![a-z0-9])',t));i=bool(re.search(rb'\\i(?![a-z0-9])',t))
            want,other=(b,i) if task=='bold' else (i,b)
            return 'done' if want and not other and b'alpha beta' in t else f'wrong: bold {b} italic {i} text {b"alpha beta" in t}'
        if k=='sevenzip':
            mode=reg(r'Software\7-Zip\FM','ListMode');panels=reg(r'Software\7-Zip\FM','Panels');n=panels[0] if panels else 1
            low=None if mode is None else mode&0xff
            if task=='large':return ('done' if low==0 else 'unchanged' if low==3 else f'wrong: list mode {mode}') if n==1 else f'wrong: {n} panels'
            return ('done' if n==2 else 'unchanged') if low==3 else f'wrong: list mode {mode}'
        try:x=json.loads(STATE.read_text())['effects']
        except Exception:return 'unchanged'
        want=['archive:q3'] if task=='archive' else ['pdf:q3']
        return 'unchanged' if not x else 'done' if x==want else f'wrong: effects {x}'

# ---------------------------------------------------------------- looking
class Hit:
    def __init__(s,e,root,path,opener=None):s.e,s.root,s.path,s.opener=e,root,path,opener;s.name=prop(e,NAME) or '';s.type=prop(e,TYPE)
class Looker:
    def __init__(s,ua,t):s.ua,s.t=ua,t
    def showing(s,wanted,opener=None):
        """The first actionable control with the name, one bulk query for each window of the application."""
        for h in s.t.windows():
            w=s.ua.window(h)
            if w is None:continue
            for e in s.ua.below(w):
                if prop(e,TYPE) in ACTIONABLE and matches(prop(e,NAME),wanted):return e
        if opener is not None:
            for e in s.ua.below(opener):
                if prop(e,TYPE) in ACTIONABLE and matches(prop(e,NAME),wanted):return e
        return None
    def openers(s):
        out=[]
        for h in s.t.windows():
            w=s.ua.window(h)
            if w is not None:out+=[e for e in s.ua.below(w) if openable(e)]
        return out
    def open(s,o,before=None):
        if not expand(o):return False
        nap(250);return True
    def walk_tree(s,root,limit=1500):
        """(element, path) for everything under root, keeping each element's place among its brothers."""
        queue=[(root,[])];i=0
        while i<len(queue) and len(queue)<limit:
            e,p=queue[i];i+=1
            for j,k in enumerate(s.ua.kids(e)):queue.append((k,p+[j]))
        return queue[1:]
    def roots(s,opener=None):
        out=[];wins=s.t.windows()
        for h in wins:
            w=s.ua.window(h)
            if w is not None:out.append(('main' if h==s.t.hwnd else 'popup:'+class_of(h),w))
        if opener is not None:out.append(('under',opener))
        return out
    def walk(s,root,path,opener=None):
        for name,e in s.roots(opener):
            if name!=root:continue
            for i in path:
                k=s.ua.kids(e)
                if i>=len(k):e=None;break
                e=k[i]
            if e is not None:return e
        return None
    def crawl(s):
        """Everything actionable that is showing, then what each closed menu or drop-down holds."""
        entries=[];seen=set()
        def take(root,el,opener):
            for e,p in s.walk_tree(el):
                n=prop(e,NAME)
                if prop(e,TYPE) in ACTIONABLE and n:
                    if opener is None:seen.add((norm(n),prop(e,TYPE)))
                    elif (norm(n),prop(e,TYPE)) in seen:continue
                    entries.append(dict(name=n,type=prop(e,TYPE),root=root,path=p,opener=opener))
        for root,w in s.roots():take(root,w,None)
        for o in [x for x in entries if x['type'] in OPENABLE]:
            e=s.walk(o['root'],o['path'])
            if e is None or norm(o['name'])=='system' or not closed(e):continue
            if not s.open(e):continue
            meta=dict(name=o['name'],type=o['type'],root=o['root'],path=o['path'])
            for h in s.t.windows():
                w=s.ua.window(h)
                if w is not None:take('main' if h==s.t.hwnd else 'popup:'+class_of(h),w,meta)
            take('under',e,meta)
            expand(e,False);nap(120)
        return entries

# ---------------------------------------------------------------- the five arms
class Arm:
    def __init__(s,kind,ua,t,saved):
        s.kind,s.ua,s.t,s.saved=kind,ua,t,saved;s.look_=Looker(ua,t);s.held=[];s.how=[];s.pressed=[];s.opener=None;s.deadline=now()+20000;s.expanded=0
    def look(s):
        for h in s.t.windows():
            w=s.ua.window(h)
            if w is not None:s.held+=[e for e in s.ua.below(w) if prop(e,TYPE) in ACTIONABLE]
    def held_one(s,wanted):
        for e in s.held:
            if matches(prop(e,NAME),wanted):
                if matches(live_name(e),wanted):s.how.append('held');return e
        return None
    def live(s,wanted):
        e=s.held_one(wanted)
        if e is not None:return e
        e=s.look_.showing(wanted,s.opener)
        if e is not None:s.how.append('searched');return e
        for o in s.look_.openers():
            if now()>s.deadline:break
            if not s.look_.open(o):continue
            s.expanded+=1
            e=s.look_.showing(wanted,o)
            if e is not None:s.how.append('explored');s.opener=o;return e
            expand(o,False);nap(100)
        return None
    def entry(s,wanted):return next((m for m in s.saved['map'] if m['type'] in ACTIONABLE and matches(m['name'],wanted)),None)
    def from_map(s,wanted,check=True):
        m=s.entry(wanted)
        if not m:return None
        oe=None
        if m['opener']:
            o=m['opener'];oe=s.look_.walk(o['root'],o['path'])
            if oe is None or(check and live_name(oe)!=o['name']):return None
            if closed(oe):s.look_.open(oe);s.expanded+=1
        e=s.look_.walk(m['root'],m['path'],oe)
        if e is None or(check and(not matches(prop(e,NAME),wanted) or prop(e,TYPE)!=m['type'])):
            if oe is not None and check:expand(oe,False);nap(100)
            return None
        s.how.append('mapped');return e
    def from_recipe(s,step):
        o=None
        if step['opener']:
            o=s.look_.showing([step['opener']])
            if o is None:return None
            if closed(o):s.look_.open(o);s.expanded+=1
        e=s.look_.showing(step['names'],o)
        if e is None:
            if o is not None:expand(o,False);nap(100)
            return None
        s.how.append('recipe');return e
    def find(s,i,wanted):
        step=s.saved['recipe'][i] if i<len(s.saved['recipe']) else None
        if s.kind=='trust':
            e=s.from_map(wanted,False);return e if e is not None else s.live(wanted)
        e=s.held_one(wanted)
        if e is not None:return e
        if s.kind=='map':e=s.from_map(wanted)
        elif s.kind=='recipe' and step:e=s.from_recipe(step)
        elif s.kind=='both' and step:
            e=s.from_map(step['names'])
            if e is None:e=s.from_recipe(step)
        return e if e is not None else s.live(wanted)
    def run(s,task):
        for i,names in enumerate(task['steps']):
            e=s.find(i,names)
            if e is None:return 'not found: '+names[0]
            n=live_name(e)
            if not press(e):return 'refused: press failed on '+names[0]
            s.pressed.append((n,names));s.opener=None;nap(80)
        return 'done'

# ---------------------------------------------------------------- setup, timed
def verified(t,task_id,wait=4000):
    end=now()+wait;st='unchanged'
    if t.key=='sevenzip':nap(150);t.close()
    while True:
        st=t.state(task_id)
        if st!='unchanged' or now()>end:return st
        nap(25)
def learn(ua,t,task):
    info={};saved=dict(map=[],recipe=[])
    t.kill();t.reset(task['id'],0)
    if t.start():
        t0=now();ua.calls=0;saved['map']=Looker(ua,t).crawl()
        info.update(map_build_ms=now()-t0,map_calls=ua.calls,map_entries=len(saved['map']))
    else:info['map_error']='did not start'
    # The recipe: one verified pass of its own, by live lookup, writing down what was operated.
    t.kill();t.reset(task['id'],0)
    if t.start():
        t0=now();a=Arm('live',ua,t,saved);steps=[];ok=True
        for names in task['steps']:
            a.opener=None;e=a.live(names)
            if e is None:ok=False;break
            step=dict(names=[live_name(e)],opener=live_name(a.opener) if a.opener is not None else None)
            if not press(e):ok=False;break
            steps.append(step);nap(80)
        verdict=verified(t,task['id']) if ok else 'not finished'
        info.update(recipe_build_ms=now()-t0,recipe_verified=verdict,recipe_steps=[' > '.join(([x['opener']] if x['opener'] else [])+x['names']) for x in steps])
        if verdict=='done':saved['recipe']=steps
    t.kill()
    info.update(map_bytes=len(json.dumps(saved['map'])),recipe_bytes=len(json.dumps(saved['recipe'])))
    return saved,info
def outdated(saved,task):
    """Out of date, simulated: every position is one place on, and the first stored name of the task no longer exists."""
    s=json.loads(json.dumps(saved))
    for m in s['map']:
        if m['path']:m['path'][-1]+=1
        if len(task['steps'])>1 and matches(m['name'],task['steps'][0]):m['name']+=' (old)'
    if s['recipe']:s['recipe'][0]['names']=[n+' (old)' for n in s['recipe'][0]['names']]
    return s

# ---------------------------------------------------------------- the person, and watching
def cursor():
    p=wintypes.POINT();u.GetCursorPos(ctypes.byref(p));return (p.x,p.y)
def front():return pid_of(u.GetForegroundWindow())
def person_in_front():
    pad=subprocess.Popen(['notepad.exe']);end=now()+5000
    while now()<end and front()!=pad.pid:nap(30)
    nap(150);return pad.pid
class Watch:
    def begin(s):
        s.mine=front();s.point=cursor();s.moves=0;s.away=0.;s.pointer=False;s.to=set();s.stop=threading.Event();s.t=threading.Thread(target=s.run);s.t.start();nap(10)
    def run(s):
        last=now();was=True
        while not s.stop.is_set():
            t=now();f=front()
            if f!=s.mine:
                s.away+=t-last
                if was:
                    s.moves+=1
                    try:s.to.add(psutil.Process(f).name())
                    except Exception:s.to.add('?')
                was=False
            else:was=True
            if cursor()!=s.point:s.pointer=True
            last=t;time.sleep(.001)
    def end(s):
        s.stop.set();s.t.join();return dict(front_moves=s.moves,front_away_ms=round(s.away),pointer_moved=s.pointer,front_to=sorted(s.to))

# ---------------------------------------------------------------- the trials
result={};rows=[];OUT=None
def save():Path(OUT).write_text(json.dumps(dict(result,rows=rows),default=str))
def target(spec,key):return Target(key,spec['electron' if key=='fixture' else 'windows'][key])
def task_mode(spec,key,task_id,condition,reps):
    ua=Uia();t=target(spec,key);task=next(x for x in t.tasks if x['id']==task_id)
    result.update(system='windows',app=key,task=task_id,condition=condition,build=t.version(),os=sys.getwindowsversion().build,stale_kind=t.stale)
    saved,info=learn(ua,t,task);result['setup']=info;print('setup',info,flush=True);save()
    rnd=random.Random(7)
    for rep in range(int(reps)):
        arms=['live','map','recipe','both','trust'];rnd.shuffle(arms)
        for kind in arms:
            row=dict(arm=kind,rep=rep)
            try:
                t.kill();t.reset(task_id,rep);real=t.stale.startswith('real')
                if not t.start(version=2 if t.web and condition=='stale' else 1):raise RuntimeError('did not start')
                if condition=='stale' and t.key=='calc':
                    shape=lambda:sorted((class_of(c),text_of(c)) for c in children(t.hwnd) if u.IsWindowVisible(c))
                    was=shape()
                    if not t.menu_command('Scientific'):raise RuntimeError('layout could not be changed')
                    row['layout_changed']=shape()!=was
                simulated=condition=='shifted' or(condition=='stale' and not real)
                a=Arm(kind,ua,t,outdated(saved,task) if simulated else saved)
                if condition=='open':a.look()
                pad=person_in_front()
                if front()!=pad:row['note']='the person could not be put in front'
                w=Watch();ua.calls=0;w.begin();a.deadline=now()+20000;t0=now()
                try:
                    said=a.run(task)
                    ms=now()-t0;used=ua.calls
                    if said=='done' and t.key!='sevenzip':
                        st=verified(t,task_id);ms=now()-t0;row.update(w.end())
                    else:
                        row.update(w.end());st=verified(t,task_id,4000 if said=='done' else 500)
                finally:w.stop.set()
                strays=[n for n,m in a.pressed if not matches(n,m)]
                verdict='wrong' if strays or st.startswith('wrong') else 'finished' if st=='done' else 'refused' if said.startswith('refused') else 'not found' if said.startswith('not found') else 'no effect'
                row.update(result=verdict,said=said,state=st,ms=ms,calls=used,how=a.how,opened=a.expanded)
                if strays:row['pressed_wrong']=strays
            except Exception as e:row.update(result='error',detail=repr(e)[:300])
            rows.append(row);save();print(rep,kind,row['result'],round(row.get('ms',0)),row.get('how'),row.get('state','')if row.get('state')!='done' else '',row.get('said','')if row.get('said')!='done' else '',row.get('front_moves'),row.get('detail',''),flush=True)
    t.kill()

# ---------------------------------------------------------------- closed applications
def file_strings(path):
    """Menu titles, string tables and description of a program, read as data. Nothing in it runs."""
    out=[];k=ctypes.windll.kernel32;v=ctypes.windll.version
    size=v.GetFileVersionInfoSizeW(path,None)
    if size:
        buf=ctypes.create_string_buffer(size);v.GetFileVersionInfoW(path,0,size,buf);p=ctypes.c_void_p();n=wintypes.UINT()
        if v.VerQueryValueW(buf,'\\VarFileInfo\\Translation',ctypes.byref(p),ctypes.byref(n)) and n.value>=4:
            lang,cp=struct.unpack('<HH',ctypes.string_at(p,4))
            for key in('FileDescription','ProductName'):
                if v.VerQueryValueW(buf,f'\\StringFileInfo\\{lang:04x}{cp:04x}\\{key}',ctypes.byref(p),ctypes.byref(n)) and n.value:out.append(ctypes.wstring_at(p,n.value).rstrip('\0'))
    k.LoadLibraryExW.restype=ctypes.c_void_p;h=k.LoadLibraryExW(path,None,0x2|0x20)
    if not h:return out
    Names=ctypes.WINFUNCTYPE(wintypes.BOOL,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p)
    k.EnumResourceNamesW.argtypes=[ctypes.c_void_p,ctypes.c_void_p,Names,ctypes.c_void_p]
    u.LoadStringW.argtypes=[ctypes.c_void_p,wintypes.UINT,wintypes.LPWSTR,ctypes.c_int]
    u.LoadMenuW.restype=ctypes.c_void_p;u.LoadMenuW.argtypes=[ctypes.c_void_p,ctypes.c_void_p]
    def strings_(mod,typ,name,_):
        if name and name<65536:
            b=ctypes.create_unicode_buffer(512)
            for i in range((name-1)*16,name*16):
                if u.LoadStringW(h,i,b,512):out.append(b.value)
        return True
    def menu_(m,depth=0):
        for i in range(max(0,u.GetMenuItemCount(m))):
            b=ctypes.create_unicode_buffer(256);u.GetMenuStringW(m,i,b,256,0x400)
            if b.value:out.append(b.value.split('\t')[0].replace('&',''))
            sub=u.GetSubMenu(m,i)
            if sub and depth<3:menu_(sub,depth+1)
    def menus_(mod,typ,name,_):
        m=u.LoadMenuW(h,name)
        if m:menu_(m)
        return True
    k.EnumResourceNamesW(h,6,Names(strings_),None);k.EnumResourceNamesW(h,4,Names(menus_),None);k.FreeLibrary.argtypes=[ctypes.c_void_p];k.FreeLibrary(h)
    return out
def words(s):return re.findall(r'[a-z0-9]+',s.lower())
def scan():
    exes={}
    def add(path,label=''):
        p=os.path.expandvars(path.strip().strip('"'))
        if not p.lower().endswith('.exe'):return
        if not os.path.exists(p):p=os.path.join(SYS,p)
        if not os.path.exists(p):return
        e=exes.setdefault(os.path.basename(p).lower(),dict(name=os.path.basename(p),path=p,ext=set(),words=set()));e['words'].update(words(label))
    base=r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths'
    for hive in(winreg.HKEY_LOCAL_MACHINE,winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(hive,base) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k,winreg.EnumKey(k,i)) as s:add(winreg.QueryValueEx(s,'')[0])
                    except OSError:pass
        except OSError:pass
    shell=comtypes.client.CreateObject('WScript.Shell',dynamic=True)
    for d in(os.environ['ProgramData'],os.environ['APPDATA']):
        for l in Path(d,'Microsoft','Windows','Start Menu').rglob('*.lnk'):
            try:add(shell.CreateShortcut(str(l)).TargetPath,l.stem)
            except Exception:pass
    def value(path,name=''):
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,path) as k:return winreg.QueryValueEx(k,name)[0]
        except OSError:return None
    def exe_of(cmd):
        m=re.match(r'\s*"([^"]+\.exe)"|\s*(.+?\.exe)',cmd or '',re.I);return os.path.basename(m.group(1) or m.group(2)).lower() if m else None
    with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,'') as root:
        for i in range(winreg.QueryInfoKey(root)[0]):
            ext=winreg.EnumKey(root,i)
            if not ext.startswith('.'):continue
            progs=[value(ext)]
            try:
                with winreg.OpenKey(root,ext+r'\OpenWithProgids') as k:progs+=[winreg.EnumValue(k,j)[0] for j in range(winreg.QueryInfoKey(k)[1])]
            except OSError:pass
            for p in filter(None,progs):
                x=exe_of(value(p+r'\shell\open\command'))
                if x in exes:exes[x]['ext'].add(ext[1:].lower());exes[x]['words'].update(words(str(value(p) or '')))
    for x,e in exes.items():
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,'Applications\\'+e['name']+r'\SupportedTypes') as k:e['ext'].update(winreg.EnumValue(k,j)[0][1:].lower() for j in range(winreg.QueryInfoKey(k)[1]))
        except OSError:pass
        e['words'].update(words(e['name'][:-4]))
        for s in file_strings(e['path']):e['words'].update(words(s))
    return [dict(name=e['name'],path=e['path'],ext=sorted(e['ext']),words=sorted(e['words'])) for e in exes.values()]
def choose(cat,req):
    scored=sorted(((sum(w in a['words'] for w in req['words'])+(4 if req['ext'] and req['ext'] in a['ext'] else 0),a) for a in cat),key=lambda x:-x[0])
    top=[f"{a['name']}={s}" for s,a in scored[:3]]
    if not scored or scored[0][0]<2:return 'none',None,top
    if len(scored)>1 and scored[1][0]==scored[0][0]:return 'ambiguous',None,top
    return scored[0][1]['name'],scored[0][1],top
def closed_mode(spec,reps):
    ua=Uia();reqs=spec['closed']['windows'];TEMP.mkdir(exist_ok=True)
    t0=now();cat=scan();build=now()-t0;file=TEMP/'catalogue.json';file.write_text(json.dumps(cat))
    result.update(system='windows',mode='closed',apps=len(cat),catalogue_build_ms=build,catalogue_bytes=file.stat().st_size,installed=[a['name'] for a in cat])
    print('catalogue',len(cat),round(build),'ms',file.stat().st_size,'bytes',flush=True)
    for rep in range(int(reps)):
        for i,req in enumerate(reqs):
            for arm in(('live','map') if rep%2==0 else('map','live')):
                quiet('taskkill','/f','/im','notepad.exe');person_in_front();w=Watch();w.begin();t=now()
                c=scan() if arm=='live' else json.loads(file.read_text())
                said,app,top=choose(c,req);name_ms=now()-t;expect=req['expect']
                row=dict(request=i,arm=arm,rep=rep,expected=expect,named=said,name_ms=name_ms,top=top,naming='right' if said.lower()==expect.lower() else 'refused' if said in('none','ambiguous') else 'wrong')
                if app and row['naming']=='right' and req['control']:
                    before=set(top_windows());t1=now();found=False;p=subprocess.Popen([app['path']]);h=None
                    while now()<t1+20000 and not found:
                        for x in top_windows():
                            if x not in before and u.GetWindowTextLengthW(x)>0:h=x
                        if h:
                            el=ua.window(h)
                            if el is not None:found=any(prop(e,TYPE) in ACTIONABLE and matches(prop(e,NAME),[req['control']]) for e in ua.below(el))
                        if not found:nap(200)
                    row.update(control=req['control'],control_found=found,open_find_ms=now()-t1)
                    if h:quiet('taskkill','/f','/t','/pid',str(pid_of(h)))
                    p.kill()
                row.update(w.end());rows.append(row);save();print(rep,i,arm,row['naming'],said,round(name_ms),row.get('control_found'),top,flush=True)

# ---------------------------------------------------------------- idle cost
def hold_mode(spec,key,what,file,pid,hwnd):
    ua=Uia();t=target(spec,key);t.pid=int(pid);t.hwnd=int(hwnd);keep=[]
    if what=='map':keep=[json.loads(Path(file).read_text())]
    if what=='picture':a=Arm('live',ua,t,dict(map=[],recipe=[]));a.look();keep=a.held
    me=psutil.Process();nap(3000);a=me.cpu_times();nap(20000);b=me.cpu_times();m=me.memory_info()
    print('HOLD '+json.dumps(dict(what=what,cpu_ms_in_20s=1000*(b.user+b.system-a.user-a.system),footprint_bytes=getattr(m,'private',m.rss),rss_bytes=m.rss,items=len(keep))),flush=True)
def idle_mode(spec,targets_path,key):
    ua=Uia();t=target(spec,key);result.update(system='windows',mode='idle',app=key)
    saved,info=learn(ua,t,t.tasks[0]);result['setup']=info;file=TEMP/'map.json';file.write_text(json.dumps(saved['map']))
    t.reset(t.tasks[0]['id'],0)
    if not t.start():return
    for rep in range(3):
        for what in('nothing','map','picture'):
            o=subprocess.run([sys.executable,__file__,'hold',OUT,targets_path,key,what,str(file),str(t.pid),str(t.hwnd)],capture_output=True,text=True,timeout=90).stdout
            for line in o.splitlines():
                if line.startswith('HOLD '):rows.append(dict(json.loads(line[5:]),rep=rep));save();print(line,flush=True)
    t.kill()

# ---------------------------------------------------------------- Electron: default against the documented switch
def exposure_mode(spec,reps):
    ua=Uia();t=target(spec,'fixture');result.update(system='windows',mode='exposure')
    for rep in range(int(reps)):
        for expose in((False,True) if rep%2==0 else(True,False)):
            t.kill();t.reset('archive',rep)
            if not t.start(expose=expose):rows.append(dict(rep=rep,switch=expose,error='did not start'));continue
            person_in_front();w=Watch();w.begin();t0=now();found=False;look=Looker(ua,t)
            while now()<t0+6000 and not found:
                found=look.showing(['Archive report']) is not None
                if not found:nap(200)
            row=dict(rep=rep,switch=expose,found=found,find_ms=now()-t0)
            row['named_controls_in_windows']=sum(1 for h in t.windows() for e in ua.below(ua.window(h)) if prop(e,TYPE) in ACTIONABLE and prop(e,NAME))
            row.update(w.end())
            row['app_rss_kb']=sum(p.info['memory_info'].rss for p in psutil.process_iter(['name','memory_info']) if (p.info['name'] or '').lower()=='electron.exe' and p.info['memory_info'])//1024
            rows.append(row);save();print(row,flush=True)
    t.kill()

if __name__=='__main__':
    comtypes.CoInitialize();mode,OUT,path=sys.argv[1:4];rest=sys.argv[4:];spec=json.loads(Path(path).read_text(encoding='utf-8'))
    if mode=='hold':hold_mode(spec,*rest)
    else:
        dict(task=task_mode,closed=closed_mode,exposure=exposure_mode,idle=lambda s,k:idle_mode(s,path,k))[mode](spec,*rest);save()
