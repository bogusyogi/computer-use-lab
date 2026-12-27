"""Bounded UI Automation probe for a disposable Windows guest. python -B probe.py OUTPUT_FOLDER
Notepad with two documents of the same name, then a virtualized list. Only fixture files are opened."""
import json,os,platform,subprocess as sp,sys,tempfile,time
from pathlib import Path
import uiautomation as ui
OUT=Path(sys.argv[1])
OUT.mkdir(parents=True,exist_ok=True)
LOG=(OUT/'probe.jsonl').open('w',encoding='utf8')
def say(what,**k):
    LOG.write(json.dumps(dict(what=what,**k))+'\n')
    LOG.flush()
    print(what,json.dumps(k)[:1800],flush=True)
def attempt(fn):
    try:return fn()
    except Exception as e:return dict(error=type(e).__name__+': '+str(e)[:200])
def node(c):
    r=dict(type=c.ControlTypeName,name=c.Name[:80],cls=c.ClassName,id=c.AutomationId[:40],hwnd=c.NativeWindowHandle,pid=c.ProcessId,runtime=list(c.GetRuntimeId()),focus=c.HasKeyboardFocus)
    pats=[]
    for p in ('ValuePattern','TextPattern','InvokePattern','SelectionItemPattern','WindowPattern','VirtualizedItemPattern','ScrollItemPattern'):
        try:
            if c.GetPattern(getattr(ui.PatternId,p)):pats.append(p)
        except Exception:pass
    return dict(r,patterns=pats)
def tree(c,d=0,limit=60,out=None):
    out=[] if out is None else out
    if len(out)<limit:
        out.append(dict(attempt(lambda:node(c)),depth=d))
        if d<6:
            for x in attempt(c.GetChildren) or []:
                if not isinstance(x,str):tree(x,d+1,limit,out)
    return out
def shot(n):attempt(lambda:ui.GetRootControl().CaptureToImage(str(OUT/(n+'.png'))))
ui.SetGlobalSearchTimeout(5)
say('system',version=platform.version(),edition=platform.win32_edition(),session=os.environ.get('SESSIONNAME'),admin=bool(__import__('ctypes').windll.shell32.IsUserAnAdmin()))
root=Path(tempfile.mkdtemp(prefix='cu-np-'))
f={}
for n,s in (('a','one'),('b','two')):
    (root/n).mkdir()
    f[n]=root/n/'same.txt'
    f[n].write_text(s)
    sp.Popen(['notepad.exe',str(f[n])])
    time.sleep(4)
def notepads():return [w for w in ui.GetRootControl().GetChildren() if w.ClassName=='Notepad']
say('windows',found=[node(w) for w in notepads()],foreground=attempt(lambda:node(ui.GetForegroundControl())),focused=attempt(lambda:node(ui.GetFocusedControl())))
for i,w in enumerate(notepads()):say('tree',index=i,nodes=tree(w))
shot('notepads')
def editor(w):
    for c,_ in ui.WalkControl(w,maxDepth=8):
        if c.ControlTypeName in ('EditControl','DocumentControl'):return c
def text(w):
    e=editor(w)
    return e.GetPattern(ui.PatternId.ValuePattern).Value if e.GetPattern(ui.PatternId.ValuePattern) else e.GetPattern(ui.PatternId.TextPattern).DocumentRange.GetText(-1)
say('texts',texts=[attempt(lambda w=w:text(w)) for w in notepads()])
def edit(w,s):
    p=editor(w).GetPattern(ui.PatternId.ValuePattern)
    return p.SetValue(s) if p else 'no value pattern'
say('set_value',r=[attempt(lambda w=w,s=s:edit(w,s)) for w,s in zip(notepads(),('draft0','draft1'))],texts=[attempt(lambda w=w:text(w)) for w in notepads()],titles=[w.Name for w in notepads()],disk={k:p.read_text() for k,p in f.items()})
sp.run(['taskkill','/f','/im','notepad.exe'],capture_output=True)
