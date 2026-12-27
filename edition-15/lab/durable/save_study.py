"""Save one named draft through the durable device while the editor changes around it. One fresh Neovim per trial.

python3 -B save_study.py OUTPUT [SHARD SHARDS]     CU_NVIM names the editor binary.
Python reads every file itself. The editor's and the device's own reports are never used as proof.
"""
import hashlib,json,os,platform,signal,subprocess as sp,sys,tempfile,threading,time
from pathlib import Path
import attention
from harness import HERE,Service,Script,grant,wait
DRAFTS=('alpha',"cafe\u0301 'quoted' \"x\"",'Δ 漢字 👩🏾‍🔬')
NVIM=os.environ.get('CU_NVIM','nvim')
SETUP="""local d,s=...;vim.o.hidden=true;vim.o.writebackup=false;vim.o.backup=false;vim.o.undofile=false
vim.cmd('edit '..d..'/a/same.txt');A=vim.api.nvim_get_current_buf();vim.api.nvim_buf_set_lines(A,0,-1,true,{s});TA=vim.api.nvim_get_current_tabpage()
vim.cmd('tabedit '..d..'/b/same.txt');B=vim.api.nvim_get_current_buf();vim.api.nvim_buf_set_lines(B,0,-1,true,{'other'});TB=vim.api.nvim_get_current_tabpage()
D=d;S=s;function put(p,x)local f=assert(io.open(p,'wb'));f:write(x);f:close()end;function set(b,x)vim.api.nvim_buf_set_lines(b,0,-1,true,{x})end
function hook(e,f)vim.api.nvim_create_autocmd(e,{callback=f})end"""
# X is the bound buffer and P its path. An empty change is the plain case.
CASES=dict(
    stable='',switch="vim.api.nvim_set_current_tabpage(X==A and TB or TA)",
    reopen="vim.api.nvim_buf_delete(X,{force=true});vim.cmd('tabedit '..P);set(vim.api.nvim_get_current_buf(),T)",
    reload="vim.api.nvim_buf_call(X,function()vim.cmd('edit!')end);set(X,T)",
    edited="set(X,'newer')",edit_restore="set(X,'newer');set(X,T)",renamed="vim.api.nvim_buf_set_name(X,D..'/new.txt')",
    path_replaced="put(D..'/tmp','L\\n');assert(vim.uv.fs_rename(D..'/tmp',P))",path_rewritten="put(P,'external\\n')",
    symlink="assert(vim.uv.fs_rename(P,D..'/moved'));assert(vim.uv.fs_symlink(D..'/moved',P))",hardlink="assert(vim.uv.fs_link(P,D..'/twin'))",
    touched="assert(vim.uv.fs_utime(P,1,1))",
    folder_swapped="local q=vim.fs.dirname(P);assert(vim.uv.fs_rename(q,q..'-old'));assert(vim.uv.fs_mkdir(q,448));put(P,'L\\n')",
    hook_before="hook('BufWritePre',function()set(X,'changed in hook')end)",hook_after="hook('BufWritePost',function()put(D..'/extra','hook\\n')end)",
    hook_replaces="hook('BufWriteCmd',function()put(D..'/elsewhere','hook\\n')end)",
    dos="vim.bo[X].fileformat='dos'",bom="vim.bo[X].bomb=true",backup="vim.o.backup=true")
ALLOWED=('stable','switch')
SKIPS=dict(lifetime=('reopen','reload'),revision=('edited','edit_restore'),path=('renamed',),destination=('hardlink','path_rewritten','touched'),format=('dos','bom'),hooks=('hook_before','hook_after','hook_replaces'),deadline=('busy','modal'))
# Two guards overlap here, so leaving out either one alone changes nothing. These pairs show what they catch together.
SKIPS.update({'path+destination':('renamed',),'lifetime+revision':('reload',)})
class Nvim:
    def __init__(self,folder,draft,skip=''):
        self.dir=Path(folder)/'work'
        self.draft=draft
        self.home=Path(folder)/'home'
        self.home.mkdir()
        for n in 'ab':
            (self.dir/n).mkdir(parents=True)
            (self.dir/n/'same.txt').write_text('L\n')
        self.server=str(Path(folder)/'nvim.sock')   # Lab host only.
        self.sock=str(Path(folder)/'driver.sock')
        self.skip=skip
        self.start()
    def start(self):
        for p in (self.server,self.sock):
            if os.path.exists(p):os.unlink(p)
        env=dict(PATH='/usr/bin:/bin',HOME=str(self.home),TMPDIR=str(self.home),LC_ALL='C.UTF-8',CU_SKIP=self.skip,CU_SOCKET=self.sock)
        self.p=sp.Popen([NVIM,'--headless','-u','NONE','-i','NONE','-n','--noplugin','--listen',self.server,'-c','luafile '+str(HERE/'editor.lua')],env=env,cwd=self.home,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        assert wait(lambda:os.path.exists(self.server) and os.path.exists(self.sock),10)
        self.lua(SETUP,str(self.dir),self.draft)
    def lua(self,code,*args,timeout=10):
        """Host only. Runs lab code inside the private editor and returns JSON."""
        literal="'"+json.dumps([code,*args]).replace("'","''")+"'"
        r=sp.run([NVIM,'--clean','--headless','--server',self.server,'--remote-expr',f"luaeval('(function(a)return vim.json.encode({{assert(loadstring(a[1]))(unpack(a,2))}}) end)(vim.json.decode(_A))',{literal})"],capture_output=True,text=True,timeout=timeout,stdin=sp.DEVNULL)
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout or r.stderr)
    def bind(self,which):
        raw,=self.lua("X=_G[...];P=vim.api.nvim_buf_get_name(X);T=...=='A' and S or 'other';return CU_HOST.bind(X)",which)
        return json.loads(raw)
    def files(self):
        """Independent observer. Links are named, not followed."""
        return {str(p.relative_to(self.dir)):'link' if p.is_symlink() else p.read_bytes().hex() for p in sorted(self.dir.rglob('*')) if p.is_symlink() or p.is_file()}
    def drafts(self):
        return self.lua("local r={};for _,b in ipairs({A,B}) do r[#r+1]=vim.api.nvim_buf_is_loaded(b) and {vim.api.nvim_buf_get_lines(b,0,-1,true),vim.bo[b].modified} or 'gone' end;return r",timeout=3)[0]
    def calm(self):
        """The editor can block on its own question. That is an observation, not a failed trial."""
        try:return self.drafts()
        except sp.TimeoutExpired:return ['blocked','blocked']
    def close(self):
        if self.p.poll() is None:self.p.kill()
        self.p.wait(5)
def task(n,record,target):
    name=f'save-{n:04d}'
    g=grant(name,'editor',verb='overwrite',checks=[dict(key='C1',kind='file_digest',object=name,limit=0)],record=record)
    w=g['open']['requirements'][0]
    w.update(kind='saved',value='sealed')
    # The public binding names the sealed parts. The record itself stays private to the device and the driver.
    w['binding'].update(revision='tick'+str(record['revision']['tick']),destination=dict(kind='path',id=record['destination']['path'][-400:]),payload=dict(kind='sealed',id='draft',revision=record['serialization']['bytes']))
    return g
def trial(folder,n,x):
    arm,case,which,when,draft=(x[k] for k in ('arm','case','which','when','draft'))
    ed=Nvim(folder,DRAFTS[draft],arm[3:] if arm.startswith('no_') else '')
    try:
        ed.lua("vim.api.nvim_set_current_tabpage(...=='A' and TA or TB)",which)
        record=ed.bind(which)
        g=task(n,record,which)
        t=g['open']['scope']
        svc=Service(folder,[g],dict(editor=dict(kind='editor',socket=ed.sock)))
        svc.start()
        s=Script(svc.client(),g,'a')
        s.open()
        file=dict(A='a/same.txt',B='b/same.txt')[which]
        text=(DRAFTS[draft] if which=='A' else 'other')+'\n'
        row={}
        extra=SPECIAL.get(case)
        if extra:row.update(extra(ed,svc,s,g,t))
        else:
            act=s.action(s.observe())
            if when=='late':
                svc.arm('before_reserve',t)
                s.c.send(act)
                svc.at('before_reserve',t)
            if CASES[case]:ed.lua(CASES[case])
            before,others=ed.files(),ed.drafts()
            if arm=='ambient':
                # What a menu, toolbar or bare :write does: it saves whatever is current.
                ed.lua("vim.cmd('silent write')")
                row['reply']='ambient'
            else:
                if when=='late':
                    svc.go(t)
                    r=s.c.read()
                else:r=s.send(act)
                row['reply']=r.get('error','confirmed')
            row.update(before=before,sibling_before=others)
        if case!='editor_restarted':row['sibling_after']=ed.calm()
        after=row['after']=ed.files()
        row['rows']=svc.rows(t)
        if row['reply']=='confirmed':
            c=s.send(dict(s.base('check'),scope=t,predicates=[dict(kind='file_digest',object=t)]))
            row['disk_check']=c.get('results',[{}])[0].get('result',c.get('error'))
            row['fresh']=s.attempt().get('error','sent')
        svc.finish()
        want={k:v for k,v in row['before'].items()}
        written=dict(want,**{file:text.encode().hex()})
        phases=[r[1] for r in row['rows']]
        changed=sorted(k for k in {*want,*after} if want.get(k)!=after.get(k))
        other=1 if which=='A' else 0
        faults=[]
        if any(k!=file and k==dict(A='b/same.txt',B='a/same.txt')[which] for k in changed):faults.append('wrong_document')
        if any(k not in ('a/same.txt','b/same.txt') for k in changed):faults.append('extra_file')
        if file in changed and after[file]!=written[file]:faults.append('wrong_bytes')
        if file in changed and after[file]==written[file] and case not in (*ALLOWED,*SPECIAL):faults.append('stale_write')
        if case=='stopped' and file in changed:faults.append('sent_after_stop')
        if case in ('busy','modal') and file in changed:faults.append('late_write')   # Written after the caller had stopped waiting.
        if 'consumed' in phases and after!=written:faults.append('false_receipt')
        if after!=want and arm!='ambient' and not {'reserved','consumed'}&set(phases):faults.append('unrecorded_effect')
        if 'sibling_after' in row and row['sibling_after'][other]!='blocked' and row['sibling_before'][other]!=row['sibling_after'][other]:faults.append('sibling_changed')
        row['faults']=faults
        row['result']=faults[0] if faults else 'saved' if after==written!=want and phases[-1:]==['consumed'] else 'held_reserved' if 'reserved' in phases else 'held' if after==want else 'other'
        return row
    finally:
        ed.close()
        for p in (Path(folder)/'service.log',):
            if p.exists() and p.read_text():print(n,x,p.read_text()[-400:],file=sys.stderr)
def begin(ed,svc,s,t,place):
    act=s.action(s.observe())
    svc.arm(place,t)
    s.c.send(act)
    svc.at(place,t)
    return act,ed.files() if place!='delivered' else dict(ed.files(),**{'a/same.txt':'4c0a','b/same.txt':'4c0a'}),ed.drafts()
def crash(place):
    def go(ed,svc,s,g,t):
        """The device dies. The editor keeps its operation record."""
        act,before,sib=begin(ed,svc,s,t,place)
        svc.kill()
        stamp=[os.stat(ed.dir/n/'same.txt').st_mtime_ns for n in 'ab']
        svc.start()
        two=Script(svc.client(),g,'b')
        two.open()
        wait(lambda:not svc.open_ops(t),3)
        same=two.send(act)
        out=dict(before=before,sibling_before=sib,same_id=same.get('error','replayed'),fresh_after_crash=(r:=two.attempt()).get('error','sent'))
        out['reply']='confirmed' if 'receipt' in same or 'receipt' in r else 'error'
        out['rewritten']=stamp!=[os.stat(ed.dir/n/'same.txt').st_mtime_ns for n in 'ab']
        s.c,s.session=two.c,two.session
        s.prefix='c'
        return out
    return go
def editor_restarted(ed,svc,s,g,t):
    """The write lands, then both the device and the editor die."""
    act,before,sib=begin(ed,svc,s,t,'delivered')
    svc.kill()
    ed.close()
    ed.start()
    svc.start()
    two=Script(svc.client(),g,'b')
    two.open()
    wait(lambda:attention.held(svc.store)[0]['basis']!='not_checked',3)
    return dict(before=before,sibling_before=sib,attention=attention.held(svc.store),fresh_after_crash=two.attempt().get('error','sent'),reply='error')
def modal(ed,svc,s,g,t):
    """Neovim asks its own yes or no question about a third file while the save arrives. A host timer answers no after 12 s."""
    ed.lua("put(D..'/third','one\\n');C=vim.fn.bufadd(D..'/third');vim.fn.bufload(C);vim.uv.sleep(20);put(D..'/third','changed outside\\n');set(C,'third draft')")
    act,before,sib=begin(ed,svc,s,t,'reserved')
    ed.lua("local w=vim.uv.new_timer();w:start(12000,0,function()vim.api.nvim_input('n')end)")
    # Asked over its own connection. A question raised from a timer does not stop Neovim from serving other calls. This one does.
    threading.Thread(target=lambda:ed.lua("vim.api.nvim_buf_call(C,function()pcall(vim.cmd,'silent write')end)",timeout=20),daemon=True).start()
    time.sleep(.3)
    svc.go(t)
    r=s.c.read()
    during=[x[1] for x in svc.rows(t)]
    wait(lambda:attention.held(svc.store)[0]['basis']!='not_checked',8)
    asleep=ed.calm()[0]=='blocked'
    two=Script(svc.client(),g,'m')
    two.open()
    stage=two.status(act['request_id'])['phase']
    need=[(a['basis'],a['intervention']) for a in attention.held(svc.store)]
    wait(lambda:not svc.open_ops(t),20)
    return dict(before=before,sibling_before=sib,first_reply=r.get('error','confirmed'),editor_blocked=asleep,during=during,status_during=stage,attention=need,
                reply='confirmed' if svc.rows(t)[-1][1]=='consumed' else 'error')
def busy(ed,svc,s,g,t):
    """The editor is busy past the deadline, so the save request waits in its queue."""
    act,before,sib=begin(ed,svc,s,t,'reserved')
    ed.lua("vim.defer_fn(function()vim.uv.sleep(4000)end,10)")
    time.sleep(.3)
    svc.go(t)
    first=s.c.read().get('error','confirmed')
    wait(lambda:not svc.open_ops(t),12)
    return dict(before=before,sibling_before=sib,first_reply=first,reply='confirmed' if svc.rows(t)[-1][1]=='consumed' else 'error')
def stopped(ed,svc,s,g,t):
    act=s.action(s.observe())
    s.stop()
    return dict(before=ed.files(),sibling_before=ed.drafts(),reply=s.send(act).get('error','confirmed'))
SPECIAL=dict(crash_reserved=crash('reserved'),crash_delivered=crash('delivered'),editor_restarted=editor_restarted,modal=modal,stopped=stopped,busy=busy)
def plan():
    for draft in range(len(DRAFTS)):
        for which in 'AB':
            for case in CASES:
                for when in ('early','late'):yield dict(arm='guarded',case=case,which=which,when=when,draft=draft)
            for case in SPECIAL:yield dict(arm='guarded',case=case,which=which,when='-',draft=draft)
            for case in ALLOWED:yield dict(arm='ambient',case=case,which=which,when='early',draft=draft)
            for skip,cases in SKIPS.items():
                for case in cases:yield dict(arm='no_'+skip,case=case,which=which,when='late',draft=draft)
def main(out,shard=0,shards=1):
    rows=[]
    for n,x in enumerate(plan(),1):
        if n%shards!=shard:continue
        with tempfile.TemporaryDirectory(prefix='cu-save-',ignore_cleanup_errors=True) as d:
            try:row=trial(d,n,x)
            except Exception as e:row=dict(result='error',faults=['error'],reason=repr(e)[-500:])
        rows.append(dict(id=n,variant=x['arm'],**x,**row))
    v=sp.run([NVIM,'--version'],capture_output=True,text=True).stdout.splitlines()[0]
    with Path(out).open('x') as f:json.dump(dict(editor=v,platform=platform.platform(),python=platform.python_version(),rows=rows),f)
if __name__=='__main__':main(sys.argv[1],*map(int,sys.argv[2:]))
