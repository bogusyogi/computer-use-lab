"""Bounded TextEdit probe for a disposable macOS guest. Every call has a limit, every reading is a JSON line.
python3 -B probe3.py OUTPUT_FOLDER"""
import json,os,platform,signal,subprocess as sp,sys,tempfile,time
from pathlib import Path
OUT=Path(sys.argv[1])
OUT.mkdir(parents=True,exist_ok=True)
LOG=(OUT/'probe3.jsonl').open('w')
def say(what,**k):
    LOG.write(json.dumps(dict(what=what,**k))+'\n')
    LOG.flush()
    print(what,json.dumps(k)[:600],flush=True)
def run(*a,limit=8):
    t=time.monotonic()
    try:r=sp.run(a,capture_output=True,text=True,timeout=limit)
    except sp.TimeoutExpired:return dict(hung=True,ms=round(1000*(time.monotonic()-t)))
    return dict(code=r.returncode,out=r.stdout.strip()[:1500],err=r.stderr.strip()[:300],ms=round(1000*(time.monotonic()-t)))
def shot(n):run('screencapture','-x',str(OUT/f'{n}.png'))
def osa(*lines,limit=8):return run('osascript',*[x for l in lines for x in ('-e',l)],limit=limit)
def te(s,**k):return osa('tell application "TextEdit" to '+s,**k)
class Pair:
    """TextEdit with two documents that share a file name, in a folder of their own."""
    def __init__(self,**prefs):
        run('killall','-9','TextEdit')
        time.sleep(.5)
        self.dir=Path(os.path.realpath(tempfile.mkdtemp(prefix='cu-te-')))
        for k,v in dict(dict(NSQuitAlwaysKeepsWindows='-bool false',ApplePersistence='-bool false',RichText='-int 0'),**prefs).items():run('defaults','write','com.apple.TextEdit',k,*v.split())
        self.f={}
        for n,s in (('a','one'),('b','two')):
            (self.dir/n).mkdir()
            self.f[n]=self.dir/n/'same.txt'
            self.f[n].write_text(s)
            run('open','-a','TextEdit',str(self.f[n]))
            time.sleep(2)
    def disk(self):return {n:p.read_text() for n,p in self.f.items()}
    def docs(self):return te('get {path, modified, text} of documents')
    def edit(self,n,s):return te(f'set text of (first document whose path is "{self.f[n]}") to "{s}"')
    def save(self,n,s,limit=8):return osa(f'with timeout of {limit-2} seconds','tell application "TextEdit" to save (every document whose path is "%s" and text is "%s")'%(self.f[n],s),'end timeout',limit=limit)
say('system',version=platform.mac_ver()[0],machine=platform.machine())
p=Pair()
say('first_event',**p.docs())
shot('first')
say('system_events',**osa('tell application "System Events" to get name of every process whose visible is true'))
shot('second')
if '--first' in sys.argv:sys.exit()
say('edit',a=p.edit('a','draftA'),b=p.edit('b','draftB'),disk=p.disk(),docs=p.docs())
say('scripted_save_of_a_behind_b',r=p.save('a','draftA'),disk=p.disk(),docs=p.docs())
m=p.f['a'].stat()
say('same_again',r=p.save('a','draftA'),rewritten=(m.st_mtime_ns,m.st_ino)!=(p.f['a'].stat().st_mtime_ns,p.f['a'].stat().st_ino))
say('wrong_text',r=p.save('b','other'),disk=p.disk())
say('case_only_difference',r=p.save('b','draftb'),disk=p.disk())
for name,prefs in (('autosave_on',dict(ApplePersistence='-bool true')),('autosave_off',{})):
    p=Pair(**prefs)
    p.edit('a','draftA')
    p.edit('b','draftB')
    seen=[]
    for step in range(5):
        seen.append(dict(p.disk(),after=step*8))
        if step==3:run('open','-a','Finder')
        if step<4:time.sleep(8)
    say('no_command_'+name,seen=seen,docs=p.docs())
p=Pair()
p.edit('a','draftA'),p.edit('b','draftB')
say('menu_save_with_b_in_front',r=osa('tell application "System Events" to tell process "TextEdit" to click menu item "Save" of menu "File" of menu bar 1'),wait=time.sleep(1),disk=p.disk())
p=Pair()
p.edit('a','draftA')
time.sleep(1.1)
p.f['a'].write_text('outside')
say('outside_write_then_save',r=p.save('a','draftA'),disk=p.disk())
shot('conflict')
p=Pair()
p.edit('a','draftA')
pid=int(run('pgrep','-x','TextEdit')['out'].split()[0])
os.kill(pid,signal.SIGSTOP)
try:r=p.save('a','draftA',limit=4)
finally:os.kill(pid,signal.SIGCONT)
frozen=p.disk()
time.sleep(3)
say('frozen_then_resumed',r=r,while_frozen=frozen,after=p.disk())
p=Pair()
say('merge_into_tabs',r=osa('tell application "System Events" to tell process "TextEdit" to click menu item "Merge All Windows" of menu "Window" of menu bar 1'),
    windows=osa('tell application "System Events" to tell process "TextEdit" to get {name, subrole} of windows'),tabs=osa('tell application "System Events" to tell process "TextEdit" to get {name, value} of radio buttons of tab group 1 of window 1'),docs=p.docs())
shot('tabs')
run('killall','-9','TextEdit')
