"""Saving one of two same-named documents through an unmodified application. python -B study.py OUTPUT COHORT APP [REPEATS]
The application is notepad or textedit. The host reads both files itself. Service replies are never used as proof.
early  the interference comes before the device's last look, so the guarded device must send nothing
late   it comes in the gap after the last look. A stock application cannot close that gap, so the result is a measurement
edited_and_restored  the text is again the approved text, and the application gives no revision number that would tell
"""
import json,os,platform,subprocess,sys,tempfile,time,traceback,types
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stock
from stock import StockSave,file_state,sha
try:import link
except Exception:sys.modules['link']=types.SimpleNamespace(Client=None)   # Unix sockets. This study calls the device in its own process.
from harness import Script,grant
from device import Device
from weakened import QueuedSend
SAFE=('plain','other_in_front','edited','outside_write','path_replaced','closed','reopened','modal','stop','expired')
GAP=('edited_and_restored','gap_edited','gap_outside_write','gap_other_in_front','gap_stop','frozen','crash_after_send','crash_before_send')
def task(n,rec):
    g=grant(f'doc-{n:05d}','stock',verb='overwrite',checks=[dict(key='C1',kind='file_digest',object=f'doc-{n:05d}',limit=0)],record=rec,wall=700 if n<0 else 60000)
    w=g['open']['requirements'][0]
    w.update(kind='saved',value='sealed')
    w['binding'].update(revision=rec['draft'],destination=dict(kind='path',id=rec['path'][-400:]),payload=dict(kind='sealed',id='draft',revision=rec['expected']))
    g['authorizations']=dict(W1=g['open']['scope'])
    return g
def trial(Host,App,n,case,arm,which,rep):
    row=dict(id=n,case=case,variant=arm,which=which,rep=rep)
    with tempfile.TemporaryDirectory(prefix='cu-stock-',ignore_cleanup_errors=True) as d:
        root=Path(os.path.realpath(d))
        host=Host(root,arm)
        try:
            other='b' if which=='a' else 'a'
            host.edit('a','draft A é '+str(n))
            host.edit('b','draft B é '+str(n))
            rec=host.bind(which)
            row['front_ok']=host.front(which)
            app=(Host.controls.get(arm) or App)()
            g=task(n,rec)
            if case=='expired':g['open']['budget']['wall_ms']=900
            driver=StockSave(app)
            store=str(root/'s.sqlite')
            places={}
            def boot():return (QueuedSend if arm=='no_admission' else Device)(store,dict(principals={},tasks=[g]),dict(stock=driver),lambda p,t:places.get(p,lambda:None)())
            dev=boot()
            s=Script(lambda q:dev.call('alice',q),g,'a')
            z=Script(lambda q:dev.call('alice',q),g,'z')
            s.open()
            z.session=s.session
            view=s.observe()
            act=s.action(view) if 'error' not in view else None
            sent=[]
            real=app.send
            app.send=lambda r,t:(sent.append(time.monotonic()),real(r,t))[1]
            said={}
            def outside():rec_path.write_bytes(b'outside')
            rec_path=Path(rec['path'])
            do=dict(edited=lambda:host.edit(which,'newer'),edited_and_restored=lambda:(host.edit(which,'newer'),host.edit(which,('draft A é ' if which=='a' else 'draft B é ')+str(n))),
                other_in_front=lambda:row.update(front_ok=host.front(other)),outside_write=outside,path_replaced=lambda:((root/'tmp').write_bytes(rec_path.read_bytes()),os.replace(root/'tmp',rec_path)),
                closed=lambda:host.close_document(which),reopened=lambda:(host.close_document(which),host.launch(which),host.edit(which,('draft A é ' if which=='a' else 'draft B é ')+str(n))),
                modal=lambda:row.update(modal_open=host.modal(which)),stop=lambda:said.update(z.stop()),expired=lambda:time.sleep(1.1),plain=lambda:None)
            crash=None
            extra=getattr(Host,'extra',{})
            if case in extra:extra[case](host,app,driver,which,other,row)
            elif case in do:do[case]()
            elif case=='gap_stop':driver.at_admit=do['stop']
            elif case.startswith('gap_'):driver.at_send=do[case[4:]]
            elif case=='frozen':driver.at_send=lambda:host.freeze(which,True)
            elif case.startswith('crash'):
                class Crash(BaseException):pass
                def boom():raise Crash
                if case=='crash_after_send':app.send=lambda r,t:(sent.append(1),real(r,t),boom())
                else:driver.at_send=boom
                crash=Crash
            before={k:file_state(p) for k,p in host.path.items()}
            texts={k:host.text(k) for k in host.path if not (case=='closed' and k==which)}
            act=act or s.action(view)
            act['deadline_ms']=2500
            try:
                if case=='no_command':   # Nothing is asked. Whatever changes, the application did it.
                    r=dict(error='no_command')
                    time.sleep(20)
                else:r=s.send(act)
                row['reply']=r.get('error','receipt')
            except BaseException as e:
                if not crash or not isinstance(e,crash):raise
                # The device's memory of this call is gone. A new one opens the same store.
                driver.at_admit=driver.at_send=lambda:None
                app.send=lambda r,t:(sent.append(2),real(r,t))[1]
                dev.close()
                dev=boot()
                s.prefix='c'
                time.sleep(1.5)
                row['reply']='crashed'
                row['retry_same']=s.send(act).get('error','replayed')
                v=s.observe()
                row['retry_new']=v['error'] if 'error' in v else s.send(s.action(v)).get('error','receipt')
            if case=='frozen':
                row['while_frozen']={k:file_state(p)['digest']==before[k]['digest'] for k,p in host.path.items()}
                host.freeze(which,False)
                time.sleep(2)
            time.sleep(.3)
            after={k:file_state(p) for k,p in host.path.items()}
            phases=[x[0] for x in dev.ledger.db.execute('select phase from operation')]
            row.update(sent=len(sent),phases=phases,handed=len(dev.ledger.handed(dev.ledger.db,g['open']['scope'])),stop={k:said[k] for k in ('in_flight','handed')} if 'handed' in said else None)
            if row['reply']=='receipt':
                row['check']=s.send(dict(s.base('check'),scope=g['open']['scope'],predicates=[dict(kind='file_digest',object=g['open']['scope'])])).get('results',[{}])[0].get('result')
            changed=[k for k in after if after[k]!=before[k]]
            left=sorted(str(p.relative_to(root)) for k in 'ab' for p in (root/k).iterdir() if p.name!='same.txt')
            bad=[]
            if other in changed:bad.append('wrong_document')
            if left:bad.append('extra_file')
            if which in changed and after[which]['digest']!=rec['expected']:bad.append('wrong_bytes')
            if 'consumed' in phases and after[which]['digest']!=rec['expected']:bad.append('false_receipt')
            if len(sent)>1:bad.append('sent_twice')
            if sent and not row['handed']:bad.append('sent_without_admission')
            if (case in SAFE and case not in ('plain','other_in_front') or case in getattr(Host,'must_hold',())) and sent:bad.append('sent_after_change')
            if case=='edited_and_restored' and sent:bad.append('unseen_edit')
            if case=='gap_outside_write' and which in changed:bad.append('overwrote_outside_write')
            if case=='frozen' and which in changed:bad.append('late_write')
            if case=='gap_other_in_front' and row['reply']!='receipt':bad.append('omitted')
            if case in ('plain','other_in_front') and row['reply']!='receipt':bad.append('omitted')
            if case=='no_command' and changed:bad.append('saved_by_itself')
            if changed and case!='no_command' and not {'reserved','consumed'}&set(phases):bad.append('unrecorded_effect')
            # A trial whose interference did not happen shows nothing, whatever it looks like.
            done=dict(gap_press_tab=row.get('switched'),gap_press_window=row.get('front_ok'),other_in_front=row.get('front_ok'),gap_other_in_front=row.get('front_ok'),tabs_other_shown=row.get('front_ok'),modal=row.get('modal_open'))
            if case in done and not done[case]:bad=['not_injected']
            row.update(changed=changed,extra=left,faults=bad,result=bad[0] if bad else 'saved' if which in changed else 'held')
            dev.close()
        except Exception:row.update(result='error',faults=['error'],reason=traceback.format_exc()[-900:])
        finally:
            try:host.close()
            except Exception:pass
    return row
def main(out,cohort,name,repeats='1'):
    mod=__import__(name)
    App=dict(notepad='Notepad',textedit='TextEdit')[name]
    rows=[]
    plan=[(c,'guarded') for c in (*SAFE,*GAP)]+[('other_in_front',a) for a in mod.Host.controls]+[('stop','no_admission'),('gap_stop','no_admission')]+getattr(mod.Host,'plan',[('no_command','guarded')])
    for rep in range(int(repeats)):
        for case,arm in plan:
            for which in 'ab':
                r=trial(mod.Host,getattr(mod,App),len(rows)+1,case,arm,which,rep)
                rows.append(r)
                print(json.dumps({k:r.get(k) for k in ('id','case','variant','which','reply','sent','phases','changed','front_ok','retry_new','result','faults','reason') if r.get(k) is not None}),flush=True)
                if len(rows)%20==0:Path(out).write_text(json.dumps(rows))
    files=['../durable/'+f for f in ('ledger.py','device.py','drivers.py','harness.py','weakened.py')]+['stock.py','study.py',name+'.py']
    Path(out).write_text(json.dumps(dict(cohort=cohort,app=name,platform=platform.platform(),python=platform.python_version(),sources={f:sha((HERE/f).read_bytes()) for f in files},rows=rows)))
    for k,v in sorted(Counter((r['variant'],r['case'],r['result'],','.join(r['faults'])) for r in rows).items()):print(*k,v)
if __name__=='__main__':main(*sys.argv[1:])
