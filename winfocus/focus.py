"""Can Windows be told not to bring a pressed application to the front?   python focus.py OUT COHORT REPEATS FIXTURE

UI Automation has a setting, AutoSetFocus, on by default. on / off = with and without it. The front is read every millisecond while
Notepad is the person's application. press = Invoke on a button. text = put text into a box through its Value pattern, as an
alternative to posted keys, which never arrived. The application's own log says what landed.
"""
import ctypes,json,os,subprocess,sys,tempfile,threading,time
from collections import Counter
from ctypes import wintypes
from pathlib import Path
import comtypes,comtypes.client
comtypes.client.GetModule('UIAutomationCore.dll')
from comtypes.gen import UIAutomationClient as U
u=ctypes.windll.user32;u.GetForegroundWindow.restype=wintypes.HWND
def front():
    h=u.GetForegroundWindow();p=wintypes.DWORD();u.GetWindowThreadProcessId(h,ctypes.byref(p));return p.value
def trial(cmd,what,auto):
    d=Path(tempfile.mkdtemp());app=subprocess.Popen([cmd,str(d)]);pad=None
    try:
        end=time.time()+40
        while not (d/'ready').exists():
            if time.time()>end:raise RuntimeError('application did not start')
            time.sleep(.05)
        time.sleep(.6);pid=int((d/'ready').read_text());ua=comtypes.client.CreateObject('{e22ad333-b25f-460c-83d0-0581107395c9}',interface=U.IUIAutomation2)
        ua.AutoSetFocus=auto;pad=subprocess.Popen(['notepad.exe']);time.sleep(2.5);mine=front()
        if mine in(pid,0):raise RuntimeError(f'the front could not be arranged: {mine}')
        root=ua.GetRootElement();cond=ua.CreatePropertyCondition(U.UIA_ProcessIdPropertyId,pid);w=root.FindFirst(U.TreeScope_Children,cond)
        if what=='press':e=w.FindFirst(U.TreeScope_Descendants,ua.CreatePropertyCondition(U.UIA_NamePropertyId,'Fast'));pat=e.GetCurrentPattern(U.UIA_InvokePatternId).QueryInterface(U.IUIAutomationInvokePattern);go=pat.Invoke
        else:
            all_=w.FindAll(U.TreeScope_Descendants,ua.CreatePropertyCondition(U.UIA_ControlTypePropertyId,U.UIA_EditControlTypeId));e=next(all_.GetElement(i) for i in range(all_.Length) if not all_.GetElement(i).GetCurrentPattern(U.UIA_ValuePatternId).QueryInterface(U.IUIAutomationValuePattern).CurrentIsReadOnly)
            pat=e.GetCurrentPattern(U.UIA_ValuePatternId).QueryInterface(U.IUIAutomationValuePattern);go=lambda:pat.SetValue('hello there')
        away=[0.];stop=threading.Event()
        def watch():
            last=time.perf_counter()
            while not stop.is_set():
                t=time.perf_counter()
                if front()!=mine:away[0]+=t-last
                last=t;time.sleep(.001)
        th=threading.Thread(target=watch);th.start();time.sleep(.05);t=time.perf_counter();go();ms=1000*(time.perf_counter()-t);time.sleep(.8);end_=front();stop.set();th.join()
        rd=lambda f:(d/f).read_text() if (d/f).exists() else '';landed='fast' in rd('log') if what=='press' else rd('text').strip()=='hello there'
        return dict(result='did_not_land' if not landed else 'front_lost' if end_!=mine else 'moved_and_returned' if away[0] else 'never_moved',away_ms=round(1000*away[0]),ms=round(ms,1),note='')
    except Exception as e:return dict(result='error',note=repr(e)[:300])
    finally:
        app.kill();app.wait()
        if pad:pad.kill()
        subprocess.run(['taskkill','/f','/im','notepad.exe'],capture_output=True)
def main(out,cohort,n,cmd):
    comtypes.CoInitialize();rows=[]
    for i in range(int(n)):
        for what in('press','text'):
            for auto in(True,False):r=trial(cmd,what,auto);rows.append(dict(what=what,auto=auto,rep=i,**r));Path(out).write_text(json.dumps(dict(cohort=cohort,rows=rows)))
    for what in('press','text'):
        for auto in(True,False):
            x=[r for r in rows if r['what']==what and r['auto']==auto];print(what,'on' if auto else 'off',dict(Counter(r['result'] for r in x)),'away ms',sorted(r.get('away_ms',-1) for r in x)[len(x)//2],x[0]['note'])
main(*sys.argv[1:])
