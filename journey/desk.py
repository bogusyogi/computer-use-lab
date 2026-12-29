"""The document as it is open in a desktop application, with text in it that the person has not saved.

Mac: doc.swift. Windows: Notepad, by messages to the one process that has this path open. No key is sent and no window comes forward.
The requested append must preserve the observed live draft. Recheck both views before claiming success.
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
    def editor_binding(path,h):
        # Keep the process and child editor initialised by the unique lookup.
        # No repeated process enumeration during each desktop sample.
        pid=T.DWORD()
        if not U.GetWindowThreadProcessId(T.HWND(h),ctypes.byref(pid)):return None
        e=U.FindWindowExW(h,None,'Edit',None)
        names=(Path(path).name+' - ',Path(path).stem+' - ')
        if not pid.value or not e or not title(h).lstrip('*').startswith(names):return None
        return (pid.value,e)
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
        b=ctypes.create_unicode_buffer(n+1)
        copied=send(e,0xD,n+1,ctypes.cast(b,ctypes.c_void_p))
        if copied is None or copied!=n or send(e,0xE)!=n:return None
        return b.value
    def append(h,text):
        e=U.FindWindowExW(h,None,'Edit',None)
        if not e:return False
        n=send(e,0xE)
        if n is None or send(e,0xB1,n,n) is None:return False
        b=ctypes.create_unicode_buffer(text)
        return send(e,0xC2,1,ctypes.cast(b,ctypes.c_void_p)) is not None
class AppDocument:
    """An open editor route. Missing draft evidence may never become a closed-file success."""
    def __init__(s,path,base):s.path=path;s.base=base
    def disk(s):
        return Path(s.path).read_bytes().decode("utf-8").replace("\r\n","\n")
    @staticmethod
    def expected(draft,ref):
        if type(draft) is not str or draft.splitlines().count(ref)>1:return None
        if ref in draft.splitlines():return draft
        return draft+("" if not draft or draft.endswith("\n") else "\n")+ref+"\n"
    def agrees(s,read,expected,seconds):
        # Keep all significant whitespace. Compare the planned draft even if
        # both sides later agree on different text. Never retry the write.
        end=time.monotonic()+seconds
        while True:
            first=s.disk()
            draft=read()
            if draft is None:return False
            if draft==first==expected and s.disk()==first:return True
            if time.monotonic()>=end:return False
            time.sleep(.1)
    def mac(s,ref):
        def tool(*a):
            r=subprocess.run([str(H/'doc'),*a],capture_output=True,text=True,timeout=30)
            return r.stdout if r.returncode==0 else None
        def read():
            value=tool('shows',s.path)
            return None if value=='no window' else value
        disk=s.disk()
        draft=read()
        desired=s.expected(draft,ref)
        if desired is None:return 'TextEdit draft unavailable or ambiguous'
        if ref in disk.splitlines():
            return '' if draft==desired and s.agrees(read,desired,0) else 'check the existing reference in TextEdit'
        if not s.base or seen(s.path)!=s.base or s.disk()!=disk or read()!=draft:
            return 'the file or draft changed before coordination'
        if tool('settle',s.path)!='':return 'cannot verify the coordinated save'
        if not s.agrees(read,draft,3):return 'TextEdit did not confirm the original draft'
        if desired==draft:return ''
        if tool('add',s.path,ref)!='':return 'the coordinated append is unconfirmed'
        return '' if s.agrees(read,desired,5) else 'cannot confirm the exact file and TextEdit draft'
    def notepad(s,ref):
        disk=s.disk()
        h=window(s.path)
        binding=editor_binding(s.path,h) if h else None
        if not binding:return 'no unique Notepad editor'
        def read():
            if editor_binding(s.path,h)!=binding:return None
            value=shows(h)
            if type(value) is not str or editor_binding(s.path,h)!=binding:return None
            return value.replace('\r\n','\n')
        draft=read()
        desired=s.expected(draft,ref)
        if desired is None:return 'Notepad draft unavailable or ambiguous'
        if ref in disk.splitlines():
            return '' if draft==desired and s.agrees(read,desired,0) else 'check the existing reference in Notepad'
        if not s.base or seen(s.path)!=s.base or s.disk()!=disk or read()!=draft:
            return 'the file or draft changed before editing'
        if draft!=desired and not append(h,desired[len(draft):].replace('\n','\r\n')):
            return 'Notepad did not confirm the append'
        if seen(s.path)!=s.base or s.disk()!=disk or read()!=desired:
            return 'the file or draft changed before saving'
        if send(h,0x111,3) is None:return 'Notepad did not finish saving'
        return '' if s.agrees(read,desired,3) else 'cannot confirm the exact file and Notepad draft'
    def add(s,ref):
        if type(ref) is not str or not ref.strip() or ref.splitlines()!=[ref] or "\x00" in ref:
            return 'invalid reference'
        try:
            return s.notepad(ref) if WIN else s.mac(ref)
        except (OSError,UnicodeError,subprocess.TimeoutExpired):
            return 'cannot confirm the document and live draft'
