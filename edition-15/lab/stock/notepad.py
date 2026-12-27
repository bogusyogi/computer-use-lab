"""Classic Windows Notepad through window messages. One process per document. Titles never show the folder."""
import ctypes as C,subprocess as sp,time
from ctypes import wintypes as W
from device import Hold
from stock import file_state,sha
u,k,nt=C.WinDLL('user32',use_last_error=True),C.WinDLL('kernel32',use_last_error=True),C.WinDLL('ntdll')
u.SendMessageTimeoutW.argtypes=[W.HWND,W.UINT,C.c_size_t,C.c_void_p,W.UINT,W.UINT,C.POINTER(C.c_size_t)]
u.SendMessageTimeoutW.restype=C.c_ssize_t
u.FindWindowExW.argtypes,u.FindWindowExW.restype=[W.HWND,W.HWND,W.LPCWSTR,W.LPCWSTR],W.HWND
u.GetForegroundWindow.restype=W.HWND
k.OpenProcess.restype=W.HANDLE
PROC=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
WM_COMMAND,WM_CLOSE,WM_GETTEXT,WM_GETTEXTLENGTH,EM_GETMODIFY,EM_SETSEL,EM_REPLACESEL,ID_SAVE=0x111,0x10,0xD,0xE,0xB8,0xB1,0xC2,3
class Hung(Exception):pass
def ask(h,m,w=0,l=None,ms=1500):
    r=C.c_size_t()
    if not u.SendMessageTimeoutW(h,m,w,l,2,int(ms),C.byref(r)):raise Hung   # 2: give up at once on a window known to hang.
    return r.value
def text(h):
    n=ask(h,WM_GETTEXTLENGTH)+1
    b=C.create_unicode_buffer(n)
    ask(h,WM_GETTEXT,n,C.cast(b,C.c_void_p))
    return b.value
def pid_of(h):
    p=W.DWORD()
    u.GetWindowThreadProcessId(W.HWND(h),C.byref(p))
    return p.value
def started(pid):
    """A process ID is reused. With its creation time it is not."""
    h=k.OpenProcess(0x1000,False,pid)
    if not h:return None
    t=[W.FILETIME() for _ in range(4)]
    ok=k.GetProcessTimes(W.HANDLE(h),*map(C.byref,t))
    k.CloseHandle(W.HANDLE(h))
    return (t[0].dwHighDateTime<<32)+t[0].dwLowDateTime if ok else None
def windows():
    out=[]
    def each(h,_):
        b=C.create_unicode_buffer(64)
        u.GetClassNameW(W.HWND(h),b,64)
        if b.value=='Notepad' and u.IsWindowVisible(W.HWND(h)):out.append(h)
        return True
    u.EnumWindows(PROC(each),0)
    return out   # Front to back, so the order changes with focus.
class Notepad:
    name='notepad'
    def look(self,r):
        h=r['window']
        if not u.IsWindow(W.HWND(h)) or pid_of(h)!=r['pid']:raise Hold('lifetime')
        edit=u.FindWindowExW(h,None,'Edit',None)
        try:return dict(instance=f"{h}:{r['pid']}:{started(r['pid'])}",path=r['path'],text=text(edit),modified=bool(ask(edit,EM_GETMODIFY)),blocked=not u.IsWindowEnabled(W.HWND(h)))
        except Hung:raise Hold('busy')
    def send(self,r,seconds):ask(r['window'],WM_COMMAND,ID_SAVE,None,1000*seconds)   # To this window, wherever the focus is.
class Keys(Notepad):
    """Control. The usual shortcut, which goes to whichever window is in front."""
    def send(self,r,seconds):
        for key,up in ((0x11,0),(0x53,0),(0x53,2),(0x11,2)):u.keybd_event(key,0,up,0)
        time.sleep(.4)
class ByTitle(Notepad):
    """Control. Finds the window again by its title."""
    def send(self,r,seconds):
        t=text(r['window'])
        ask(next(h for h in windows() if text(h)==t),WM_COMMAND,ID_SAVE,None,1000*seconds)
class Host:
    """The lab's own hands. The device never gets these."""
    ending='\r\n'
    controls=dict(front_key=Keys,by_title=ByTitle)
    def __init__(self,folder,arm='guarded'):
        self.dir,self.p,self.h=folder,{},{}
        self.path={}
        for n,s in (('a','one'),('b','two')):
            (folder/n).mkdir()
            self.path[n]=folder/n/'same.txt'
            self.path[n].write_bytes(s.encode())
            self.launch(n)
    def launch(self,n):
        self.p[n]=sp.Popen(['notepad.exe',str(self.path[n])])
        end=time.monotonic()+15
        while time.monotonic()<end:
            hit=[h for h in windows() if pid_of(h)==self.p[n].pid]
            if hit and u.FindWindowExW(hit[0],None,'Edit',None):break
            time.sleep(.05)
        else:raise RuntimeError('no window')
        self.h[n]=hit[0]
        time.sleep(.2)
    def edit(self,n,s):
        e=u.FindWindowExW(self.h[n],None,'Edit',None)
        ask(e,EM_SETSEL,0,C.c_void_p(-1))
        ask(e,EM_REPLACESEL,1,C.cast(C.create_unicode_buffer(s),C.c_void_p))
    def bind(self,n):
        t=text(u.FindWindowExW(self.h[n],None,'Edit',None))
        r=dict(window=self.h[n],pid=self.p[n].pid,path=str(self.path[n]),draft=sha(t.encode()),expected=sha(t.encode()),before=file_state(self.path[n]))
        return dict(r,instance=f"{r['window']}:{r['pid']}:{started(r['pid'])}")
    def front(self,n):
        """Windows restricts who may take the foreground, so say whether it worked."""
        u.keybd_event(0x12,0,0,0)
        u.SetForegroundWindow(W.HWND(self.h[n]))
        u.keybd_event(0x12,0,2,0)
        time.sleep(.3)
        return u.GetForegroundWindow()==self.h[n]
    def text(self,n):return text(u.FindWindowExW(self.h[n],None,'Edit',None))
    def close_document(self,n):
        self.p[n].kill()
        self.p[n].wait(10)
    def modal(self,n):
        """The About box. Notepad's own window is disabled while it is open."""
        u.PostMessageW(W.HWND(self.h[n]),WM_COMMAND,65,0)
        time.sleep(1)
        return not u.IsWindowEnabled(W.HWND(self.h[n]))
    def freeze(self,n,on):
        h=k.OpenProcess(0x800,False,self.p[n].pid)
        (nt.NtSuspendProcess if on else nt.NtResumeProcess)(W.HANDLE(h))
        k.CloseHandle(W.HANDLE(h))
    def close(self):
        for p in self.p.values():
            p.kill()
            p.wait(10)
