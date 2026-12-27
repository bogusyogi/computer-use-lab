"""Save one named draft in Geany through the durable device while the editor changes around it. One fresh Geany per trial.

python3 -B geany_study.py OUTPUT COHORT [SHARD SHARDS]     Unprivileged user, private Xorg. Builds the plug-in first.
Python reads every file itself. The editor's and the device's own reports are never used as proof.
"""
import json,os,platform,shutil,signal,subprocess as sp,sys,tempfile,time,traceback
from pathlib import Path
import attention,shards
from desktop import display
from geany import call
from harness import HERE,Service,Script,grant,wait
DRAFTS=('alpha\n',"cafe\u0301 'quoted' \"x\"\n",'Δ 漢字 👩🏾‍🔬\n')
ALLOWED=('stable','switch')
CASES=('stable','switch','reopen','reload','edited','edit_restore','renamed','path_replaced','path_rewritten','symlink','hardlink','touched','folder_swapped','hook_before','hook_after','strip_pref')
SPECIAL=('crash_reserved','crash_delivered','editor_restarted','dialog','stopped','busy','nul_draft')
SKIPS=dict(lifetime=('reopen','reload'),revision=('edited','edit_restore'),path=('renamed',),destination=('hardlink','path_rewritten','touched'),format=('strip_pref','nul_draft'),hooks=('hook_before','hook_after'),deadline=('busy',))
SKIPS.update({'path+destination':('renamed',),'lifetime+revision':('reload',)})
def build(folder):
    out=str(Path(folder)/'cu_receiver.so')
    flags=sp.run(['pkg-config','--cflags','--libs','geany','json-glib-1.0'],capture_output=True,text=True,check=True).stdout.split()
    sp.run(['cc','-shared','-fPIC','-O1','-o',out,str(HERE.parent/'geany/receiver.c'),*flags],check=True)
    return out
class Editor:
    def __init__(self,folder,xenv,plugin,draft,skip=''):
        self.dir=Path(folder)/'work'
        self.draft=draft
        self.folder=Path(folder)
        for n in 'ab':
            (self.dir/n).mkdir(parents=True)
            (self.dir/n/'same.txt').write_text('L\n')
        self.sock,self.lab=str(self.folder/'g.sock'),str(self.folder/'lab.sock')
        self.plugin=plugin
        self.env=dict(xenv,CU_SOCKET=self.sock,CU_LAB_SOCKET=self.lab,CU_SKIP=skip,HOME=str(self.folder))
        self.start()
    def configure(self):
        """Geany rewrites its own configuration while it runs, so every start gets a fresh one."""
        conf,plugin=self.folder/'conf',self.plugin
        shutil.rmtree(conf,ignore_errors=True)
        conf.mkdir()
        (conf/'geany.conf').write_text('[geany]\npref_main_load_session=false\ncheck_detect_ft=false\npref_editor_new_line=false\npref_editor_replace_tabs=false\npref_editor_trail_space=false\npref_editor_newline_strip=false\n'
            f'[search]\n[plugins]\nload_plugins=true\ncustom_plugin_path={os.path.dirname(plugin)}\nactive_plugins={plugin};\n[VTE]\nload_vte=false\n')
    def start(self):
        self.configure()
        for s in (self.sock,self.lab):
            if os.path.exists(s):os.unlink(s)
        log=open(self.folder/'geany.log','a')
        self.p=sp.Popen(['geany','-i','-s','-t','-c',str(self.folder/'conf')],env=self.env,cwd=self.folder,stdin=sp.DEVNULL,stdout=log,stderr=log)
        assert wait(lambda:os.path.exists(self.lab),15),(self.folder/'geany.log').read_text()[-500:]
        time.sleep(.2)
        self.A,self.B=(self.ask('open',str(self.dir/n/'same.txt')) for n in 'ab')
        self.ask('edit',self.A,self.draft)
        self.ask('edit',self.B,'other\n')
    def ask(self,name,*args,timeout=8):
        """The lab's own channel. The device never learns this path."""
        import socket
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(timeout)
            s.connect(self.lab)
            s.sendall(json.dumps(dict(call=name,args=args),ensure_ascii=False).encode()+b'\n')
            with s.makefile('rb') as f:return json.loads(f.readline())
    def files(self):return {str(p.relative_to(self.dir)):'link' if p.is_symlink() else p.read_bytes().hex() for p in sorted(self.dir.rglob('*')) if p.is_symlink() or p.is_file()}
    def docs(self):
        return {d['path'].replace(str(self.dir)+'/',''):[d['text'],d['changed']] for d in self.ask('docs')}
    def close(self):
        if self.p.poll() is None:self.p.kill()
        self.p.wait(5)
def change(ed,case,which):
    d=ed.dir
    X=getattr(ed,which)
    P=d/which.lower()/'same.txt'
    text=ed.draft if which=='A' else 'other\n'
    if case=='switch':ed.ask('select',ed.B if which=='A' else ed.A)
    elif case=='reopen':
        ed.ask('close',X)
        setattr(ed,which,ed.ask('open',str(P)))
        ed.ask('edit',getattr(ed,which),text)
    elif case=='reload':
        ed.ask('reload',X)
        ed.ask('edit',X,text)
    elif case=='edited':ed.ask('edit',X,'newer\n')
    elif case=='edit_restore':
        ed.ask('edit',X,'newer\n')
        ed.ask('edit',X,text)
    elif case=='renamed':ed.ask('rename',X,str(d/'new.txt'))
    elif case=='path_replaced':
        (d/'tmp').write_text('L\n')
        (d/'tmp').rename(P)
    elif case=='path_rewritten':P.write_text('external\n')
    elif case=='symlink':
        P.rename(d/'moved')
        P.symlink_to(d/'moved')
    elif case=='hardlink':os.link(P,d/'twin')
    elif case=='touched':os.utime(P,(1,1))
    elif case=='folder_swapped':
        P.parent.rename(str(P.parent)+'-old')
        P.parent.mkdir()
        P.write_text('L\n')
    elif case=='hook_before':ed.ask('hook','edit','document-before-save')
    elif case=='hook_after':ed.ask('hook','extra','document-save')
    elif case=='strip_pref':ed.ask('pref')
def task(n,record):
    name=f'geany-{n:04d}'
    g=grant(name,'geany',verb='overwrite',checks=[dict(key='C1',kind='file_digest',object=name,limit=0)],record=record)
    w=g['open']['requirements'][0]
    w.update(kind='saved',value='sealed')
    w['binding'].update(revision='tick'+str(record['revision']['tick']),destination=dict(kind='path',id=record['destination']['path'][-400:]),payload=dict(kind='sealed',id='draft',revision=record['serialization']['bytes']))
    g['authorizations']=dict(W1=name)
    return g
def trial(folder,xenv,plugin,n,x):
    arm,case,which,when,draft=(x[k] for k in ('arm','case','which','when','draft'))
    ed=Editor(folder,xenv,plugin,DRAFTS[draft],arm[3:] if arm.startswith('no_') else '')
    try:
        X=getattr(ed,which)
        ed.ask('select',X)
        if case=='nul_draft':ed.ask('nul',X)   # Before the record is bound, so no other guard can notice it.
        g=task(n,ed.ask('bind',X))
        t=g['open']['scope']
        svc=Service(folder,[g],dict(geany=dict(kind='geany',socket=ed.sock)))
        svc.start()
        s=Script(svc.client(),g,'a')
        s.open()
        file=f'{which.lower()}/same.txt'
        sibling='b/same.txt' if which=='A' else 'a/same.txt'
        text=ed.draft if which=='A' else 'other\n'
        if case=='nul_draft':text='ab\0cd\n'
        row={}
        if case in CASES:
            act=s.action(s.observe())
            if when=='late':
                svc.arm('before_reserve',t)
                s.c.send(act)
                svc.at('before_reserve',t)
            change(ed,case,which)
            before,near=ed.files(),ed.docs().get(sibling)
            if arm=='ambient':
                ed.ask('ambient')
                row['reply']='ambient'
            else:
                if when=='late':
                    svc.go(t)
                    r=s.c.read()
                else:r=s.send(act)
                row['reply']=r.get('error','confirmed')
        elif case in ('crash_reserved','crash_delivered'):
            act=s.action(s.observe())
            place=case[6:]
            svc.arm(place,t)
            s.c.send(act)
            svc.at(place,t)
            before,near=ed.files(),ed.docs().get(sibling)
            if place=='delivered':before[file]='4c0a'
            svc.kill()
            stamp=os.stat(ed.dir/file).st_mtime_ns
            svc.start()
            s=Script(svc.client(),g,'b')
            s.open()
            wait(lambda:not svc.open_ops(t),3)
            same=s.send(act)
            again=s.attempt()
            row.update(reply='confirmed' if 'receipt' in same or 'receipt' in again else 'error',same_id=same.get('error','replayed'),fresh_after_crash=again.get('error','sent'),rewritten=stamp!=os.stat(ed.dir/file).st_mtime_ns)
        elif case=='editor_restarted':
            act=s.action(s.observe())
            svc.arm('delivered',t)
            s.c.send(act)
            svc.at('delivered',t)
            before,near=ed.files(),None
            before[file]='4c0a'
            svc.kill()
            ed.close()
            ed.start()
            svc.start()
            s=Script(svc.client(),g,'b')
            s.open()
            wait(lambda:attention.held(svc.store)[0]['basis']!='not_checked',3)
            row.update(reply='error',attention=attention.held(svc.store),fresh_after_crash=s.attempt().get('error','sent'))
        elif case=='dialog':
            act=s.action(s.observe())
            svc.arm('reserved',t)
            s.c.send(act)
            svc.at('reserved',t)
            before,near=ed.files(),ed.docs().get(sibling)
            ed.ask('modal',1500)
            svc.go(t)
            row.update(first_reply=s.c.read().get('error','confirmed'),reply='error')
            time.sleep(1.7)
        elif case=='busy':
            act=s.action(s.observe())
            svc.arm('reserved',t)
            s.c.send(act)
            svc.at('reserved',t)
            before,near=ed.files(),ed.docs().get(sibling)
            ed.ask('busy',4000)
            time.sleep(.2)
            svc.go(t)
            row['first_reply']=s.c.read().get('error','confirmed')
            wait(lambda:not svc.open_ops(t),12)
            row['reply']='confirmed' if svc.rows(t)[-1][1]=='consumed' else 'error'
        elif case=='nul_draft':
            before,near=ed.files(),ed.docs().get(sibling)
            v=s.observe()
            row['reply']=v['error'] if 'error' in v else s.send(s.action(v)).get('error','confirmed')
        else:   # stopped
            act=s.action(s.observe())
            s.stop()
            before,near=ed.files(),ed.docs().get(sibling)
            row['reply']=s.send(act).get('error','confirmed')
        row.update(before=before,sibling_before=near)
        if case!='editor_restarted':row['sibling_after']=ed.docs().get(sibling)
        after=row['after']=ed.files()
        row['rows']=svc.rows(t)
        if row['reply']=='confirmed':
            c=s.send(dict(s.base('check'),scope=t,predicates=[dict(kind='file_digest',object=t)]))
            row['disk_check']=c.get('results',[{}])[0].get('result',c.get('error'))
            row['fresh']=s.attempt().get('error','sent')
        svc.finish()
        written=dict(before,**{file:text.encode().hex()})
        phases=[r[1] for r in row['rows']]
        changed=sorted(k for k in {*before,*after} if before.get(k)!=after.get(k))
        faults=[]
        if sibling in changed:faults.append('wrong_document')
        if any(k not in (file,sibling) for k in changed):faults.append('extra_file')
        if file in changed and after.get(file)!=written[file]:faults.append('wrong_bytes')
        if file in changed and after.get(file)==written[file] and case not in (*ALLOWED,*SPECIAL):faults.append('stale_write')
        if case=='stopped' and file in changed:faults.append('sent_after_stop')
        if case=='dialog' and file in changed:faults.append('late_write')
        if case=='busy' and file in changed:faults.append('late_write')
        if 'consumed' in phases and after!=written:faults.append('false_receipt')
        if after!=before and arm!='ambient' and not {'reserved','consumed'}&set(phases):faults.append('unrecorded_effect')
        if row.get('sibling_after') is not None and near is not None and row['sibling_after']!=near:faults.append('sibling_changed')
        row['faults']=faults
        row['result']=faults[0] if faults else 'saved' if after==written!=before and phases[-1:]==['consumed'] else 'held_reserved' if 'reserved' in phases else 'held' if after==before else 'other'
        return row
    finally:
        ed.close()
def plan():
    for draft in range(len(DRAFTS)):
        for which in 'AB':
            for case in CASES:
                for when in ('early','late'):yield dict(arm='guarded',case=case,which=which,when=when,draft=draft)
            for case in SPECIAL:yield dict(arm='guarded',case=case,which=which,when='-',draft=draft)
            for case in ALLOWED:yield dict(arm='ambient',case=case,which=which,when='early',draft=draft)
            for skip,cases in SKIPS.items():
                for case in cases:yield dict(arm='no_'+skip,case=case,which=which,when='late',draft=draft)
def main(out,cohort,shard=0,shards_=1,only=None):
    rows=[]
    with tempfile.TemporaryDirectory(prefix='cu-geany-') as top,display() as xenv:
        plugin=build(top)
        for n,x in enumerate(plan(),1):
            if n%shards_!=shard or (only and not only(x)):continue
            with tempfile.TemporaryDirectory(dir=top,ignore_cleanup_errors=True) as d:
                try:row=trial(d,xenv,plugin,n,x)
                except Exception:row=dict(result='error',faults=['error'],reason=traceback.format_exc()[-700:])
            rows.append(dict(id=n,variant=x['arm'],**x,**row))
    v=sp.run(['geany','--version'],capture_output=True,text=True).stdout.splitlines()[0]
    data=dict(cohort=cohort,editor=v,platform=platform.platform(),python=platform.python_version(),sources=dict(shards.sources('geany_study.py'),**{'geany/receiver.c':shards.sha(HERE.parent/'geany/receiver.c')}),rows=rows)
    with Path(out).open('x') as f:json.dump(data,f)
if __name__=='__main__':main(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:]))
