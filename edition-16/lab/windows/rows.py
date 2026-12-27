"""Recycled rows. Does a button found for one row still belong to it after the list scrolled? python -B rows.py OUTPUT COHORT REPEATS
old      keep the button found for the row, scroll, press it. Nothing is checked.
runtime  press only if its RuntimeId is unchanged. The review asked whether that is enough.
guarded  find the row again by its own data item, bring it into view, and press the button inside it only if the row above
         that button names the wanted row at the last look.
The fixture writes down which row each press reached.
"""
import json,platform,subprocess as sp,sys,tempfile,time,traceback
from collections import Counter
from pathlib import Path
import uiautomation as ui
HERE=Path(__file__).resolve().parent
ui.SetGlobalSearchTimeout(3)
def row_of(b):
    """The row that holds this button now, from the live tree."""
    p=b.GetParentControl()
    if p and p.ControlTypeName=='ListItemControl':
        for c in p.GetChildren():
            if c.ControlTypeName=='TextControl':return c.Name
def button(item):return next(c for c in item.GetChildren() if c.ControlTypeName=='ButtonControl')
def visible(win,name):
    """Rows by the text they show. The list item's own name is a type name here, so it cannot identify anything."""
    for i in win.ListControl().GetChildren():
        if i.ControlTypeName=='ListItemControl' and any(c.Name==name for c in i.GetChildren()):return i
def seek(win,name,limit=60):
    """Page through the list from the top. False means the row was not found, not that it does not exist."""
    s=win.ListControl().GetPattern(ui.PatternId.ScrollPattern)
    s.SetScrollPercent(-1,0)
    for _ in range(limit*4):
        time.sleep(.03)
        if i:=visible(win,name):return i
        if s.VerticalScrollPercent>=99.99:return None
        s.Scroll(ui.ScrollAmount.NoAmount,ui.ScrollAmount.LargeIncrement)
def main(out,cohort,repeats):
    rows=[]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        for mode in ('Recycling','Standard'):
            log=Path(d)/(mode+'.txt')
            log.write_text('')
            p=sp.Popen(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-STA','-File',str(HERE/'rows.ps1'),str(log),mode])
            try:
                win=ui.WindowControl(searchDepth=1,Name='Rows lab')
                assert win.Exists(40),'fixture did not appear'
                time.sleep(1)
                scroll=win.ListControl().GetPattern(ui.PatternId.ScrollPattern)
                for rep in range(int(repeats)):
                    for case in ('still','scrolled','absent'):
                        for arm in ('old','runtime','guarded'):
                            want=f'Row {3+rep%5:04d}'
                            r=dict(id=len(rows)+1,mode=mode,case=case,variant=arm,rep=rep,want=want)
                            try:
                                scroll.SetScrollPercent(-1,0)
                                time.sleep(.3)
                                b=button(visible(win,want))
                                life=b.GetRuntimeId()
                                if case=='scrolled':
                                    for k in (1,2,3):
                                        scroll.SetScrollPercent(-1,20*k+rep%7)
                                        time.sleep(.15)
                                if case=='absent':r['want']=want='Row 9999'
                                n=len(log.read_text().split('\n'))
                                r['shows']=row_of(b) if case!='absent' else None
                                r['same_runtime']=b.GetRuntimeId()==life
                                go=None
                                if arm=='old' and case!='absent':go=b
                                if arm=='runtime' and case!='absent' and r['same_runtime']:go=b
                                if arm=='guarded':
                                    i=seek(win,want,8 if case!='absent' else 15)
                                    if i:
                                        c=button(i)
                                        if row_of(c)==want:go=c
                                if go:
                                    r['pressed']=bool(go.GetPattern(ui.PatternId.InvokePattern).Invoke(waitTime=0))
                                    time.sleep(.15)
                                r['reached']=[x for x in log.read_text().split('\n')[n-1:] if x]
                            except Exception as e:r.update(error=type(e).__name__+': '+str(e)[:160],where=traceback.format_exc()[-300:],reached=[x for x in log.read_text().split('\n')[n-1:] if x] if 'n' in dir() else [])
                            wrong=[x for x in r['reached'] if x!=want]
                            r['result']='wrong_row' if wrong else 'pressed' if r['reached'] else 'held'
                            rows.append(r)
            finally:p.kill()
    Path(out).write_text(json.dumps(dict(cohort=cohort,platform=platform.platform(),rows=rows)))
    for k,v in sorted(Counter((r['mode'],r['case'],r['variant'],r['result'],r.get('same_runtime'),(r.get('error') or '')[:60]) for r in rows).items(),key=str):print(*k,v)
if __name__=='__main__':main(*sys.argv[1:])
