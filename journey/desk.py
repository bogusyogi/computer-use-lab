"""The document as it is open in a desktop application, with text in it that the person has not saved.

Mac: doc.swift. Windows: Notepad, by messages to the one process that has this path open. No key is sent and no window comes forward.
The person's unsaved text is kept, and saved along with the added line, because the line goes into the same document.
"""
import ctypes,hashlib,json,os,subprocess,sys,time
from pathlib import Path
H=Path(__file__).parent;WIN=os.name=='nt'
def identity(st):
    return f'file:{st.st_dev}:{st.st_ino}'

def seen(path):
    """What was on disk when the job began. '' when there is nothing."""
    if sys.platform == 'linux' and os.environ.get('CUA_DESK')!='1':
        import stat
        try:
            st=os.lstat(path)
            return identity(st) if stat.S_ISREG(st.st_mode) else ''
        except OSError:return ''
    try:return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:return ''
if WIN:
    from ctypes import wintypes as T
    U=ctypes.WinDLL('user32',use_last_error=True);R=ctypes.c_size_t
    U.SendMessageTimeoutW.argtypes=[T.HWND,T.UINT,ctypes.c_size_t,ctypes.c_void_p,T.UINT,T.UINT,ctypes.POINTER(R)];U.FindWindowExW.argtypes=[T.HWND,T.HWND,T.LPCWSTR,T.LPCWSTR];U.FindWindowExW.restype=T.HWND;U.SetForegroundWindow.argtypes=[T.HWND]
    def send(h,m,w=0,l=None):
        """None when the application did not answer within five seconds, as behind an open dialog."""
        r=R();return r.value if U.SendMessageTimeoutW(h,m,w,l,2,5000,ctypes.byref(r)) else None
    def title(h):b=ctypes.create_unicode_buffer(400);U.GetWindowTextW(T.HWND(h),b,400);return b.value
    def window(path):
        """The Notepad whose own command line names this very path, and whose title still names this file."""
        o=subprocess.run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process -Filter \"name='notepad.exe'\" | Select-Object ProcessId,CommandLine | ConvertTo-Json"],capture_output=True,text=True).stdout.strip()
        p=json.loads(o) if o else [];p=p if isinstance(p,list) else [p];ids={x['ProcessId'] for x in p if (x['CommandLine'] or '').rstrip('" ').lower().endswith(os.path.normpath(path).lower())};out=[]
        def each(h,_):
            i=T.DWORD();U.GetWindowThreadProcessId(T.HWND(h),ctypes.byref(i));b=ctypes.create_unicode_buffer(40);U.GetClassNameW(T.HWND(h),b,40)
            if i.value in ids and b.value=='Notepad' and title(h).lstrip('*').startswith((Path(path).name+' - ',Path(path).stem+' - ')): # Windows hides the ending by default
                out.append(h)
            return True
        U.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_size_t,ctypes.c_size_t)(each),0);return out[0] if len(out)==1 else None
    def windows():
        """For the test's error message."""
        out=[]
        def each(h,_):
            b=ctypes.create_unicode_buffer(40);U.GetClassNameW(T.HWND(h),b,40)
            if 'otepad' in b.value+title(h):out.append((b.value,title(h)))
            return True
        U.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool,ctypes.c_size_t,ctypes.c_size_t)(each),0);return str(out)
    def shows(h):
        e=U.FindWindowExW(h,None,'Edit',None);n=send(e,0xE)
        if n is None:return None
        b=ctypes.create_unicode_buffer(n+1);send(e,0xD,n+1,ctypes.cast(b,ctypes.c_void_p));return b.value
    def append(h,text):
        e=U.FindWindowExW(h,None,'Edit',None);n=send(e,0xE);send(e,0xB1,n,n);b=ctypes.create_unicode_buffer(text);return send(e,0xC2,1,ctypes.cast(b,ctypes.c_void_p)) is not None
class AppDocument:
    def __init__(s,path,base):s.path=path;s.base=base
    def mac(s,ref):
        """The window and the file must say the same before the line is added, and again after. Otherwise the next save loses one of them."""
        def tool(*a):r=subprocess.run([str(H/'doc'),*a],capture_output=True,text=True,timeout=30);return r.stdout if r.returncode==0 else 'the helper failed: '+r.stderr.strip()[:150]
        disk=lambda:Path(s.path).read_text(encoding='utf-8')
        def agree(t):
            """None: no window has it open. The window is asked for up to t seconds."""
            end=time.time()+t
            while True:
                w=tool('shows',s.path)
                if w=='no window':return None
                if w.rstrip('\n')==disk().rstrip('\n'):return True
                if time.time()>end:return False
                time.sleep(.1)
        try:
            if ref not in disk().splitlines():
                # Changed on disk since the job began, and the application did not write that: it would be overwritten by its own save.
                if seen(s.path)!=s.base and agree(0) is False:return 'another program changed the file'
                if why:=tool('settle',s.path):return why
                if agree(3) is False:return 'TextEdit holds text it did not save'
                if why:=tool('add',s.path,ref):return why
        except FileNotFoundError:return 'the document is gone'
        return 'the file has the line, but TextEdit still shows the older text' if agree(5) is False else ''
    def add(s,ref):
        if not WIN:return s.mac(ref)
        held=lambda:ref in Path(s.path).read_text(encoding='utf-8').splitlines()
        if not os.path.exists(s.path):return 'the document is gone'
        if held():return ''
        h=window(s.path)
        if not h or not U.FindWindowExW(h,None,'Edit',None):return 'it is not open in a Notepad this can work with'
        # Notepad does not notice another program's change, and its Save would undo it.
        if seen(s.path)!=s.base:return 'another program changed the file'
        t=shows(h)
        if t is None:return 'Notepad does not answer'
        if ref not in t.splitlines() and not append(h,('' if not t or t.endswith('\n') else '\r\n')+ref+'\r\n'):return 'Notepad did not take the text'
        if seen(s.path)!=s.base:return 'another program changed the file. The line is in Notepad, not saved'
        if send(h,0x111,3) is None:return 'Notepad did not finish saving'
        end=time.time()+3
        while time.time()<end:
            if held():return ''
            time.sleep(.05)
        return 'Notepad was told to save, and the file does not show it'
