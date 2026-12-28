"""When does a coordinated read make TextEdit save its unsaved text?   python3 -B textedit_why.py OUT REPEATS      GitHub's Mac only: it takes over the screen

The way tabs/ did it worked 30 of 30, the journey's way 0 of 2. One thing is changed at a time. disk = the file right after, and 3 s later.
"""
import itertools,json,os,subprocess,sys,tempfile,time
from pathlib import Path
H=Path(__file__).parent;tool=lambda *a:subprocess.run([str(H/'doc'),*a],capture_output=True,text=True,timeout=40)
def until(f,t=20):
    end=time.time()+t
    while not f():
        if time.time()>end:raise TimeoutError
        time.sleep(.1)
def trial(opened,text,then):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        a,b=f'{d}/Northwind notes.txt',f'{d}/Northwind notes (old).txt'
        for f in(a,b):Path(f).write_text('My notes\n')
        subprocess.run(['killall','-9','TextEdit'],capture_output=True);time.sleep(.5)
        for g in([[a,b]] if opened=='together' else [[a],[b]]):
            subprocess.run(['open','-a','TextEdit',*g],check=True)
            for f in g:until(lambda:tool('shows',f).stdout not in('','no window'))
        r=tool('draft' if text=='inserted' else 'type',a,'My unsaved line')
        if then=='other in front':tool('front',b)
        if then=='same in front':tool('front',a)
        time.sleep(1);shows=tool('shows',a).stdout;early=Path(a).read_text();t=time.time();why=tool('settle',a).stdout;ms=round(1000*(time.time()-t));now=Path(a).read_text();time.sleep(3);late=Path(a).read_text()
        return dict(opened=opened,text=text,then=then,window=shows,saved_by_itself='unsaved' in early,right_after='unsaved' in now,after_3s='unsaved' in late,why=why,ms=ms,draft=r.stdout)
rows=[]
for rep in range(int(sys.argv[2])):
    for c in itertools.product(('together','separately'),('inserted','typed'),('nothing','same in front','other in front')):
        try:r=trial(*c)
        except Exception as e:r=dict(zip(('opened','text','then'),c),error=repr(e))
        rows.append(r);print(json.dumps(r),flush=True);Path(sys.argv[1]).write_text(json.dumps(dict(rows=rows)))
