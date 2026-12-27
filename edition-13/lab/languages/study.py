"""Does the Edition 12 accelerator repair survive languages that no earlier step used? Live Mousepad, private desktop.

python3 -B study.py OUTPUT      CU_GI_PYTHON names a Python with GI. Locales and Mousepad catalogs must be installed.
Every language was fixed in LANGS before the first run. None is in the training set, the repair set or the earlier live checks.
Rules, reused from lab/extended:   label   one item whose catalog meaning is exactly Save
                                   repair  label first, otherwise the one item that can mean Save and shows Ctrl+S
                                   key     the one item that shows Ctrl+S, whatever its label (control)
The remap arm moves Ctrl+S from Save to Print in the private profile, as a user could.
"""
import json,os,subprocess as sp,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'durable'),str(HERE.parent/'extended')]
LANGS='ast_ES be_BY bg_BG ca_ES da_DK el_GR et_EE eu_ES gl_ES he_IL hr_HR hu_HU hy_AM id_ID is_IS kk_KZ lt_LT ms_MY nb_NO ro_RO sk_SK sl_SI sq_AL sr_RS th_TH'.split()
REMAP='(gtk_accel_path "<Actions>/win.file.save" "")\n(gtk_accel_path "<Actions>/win.file.print" "<Primary>s")\n'
def save_key(k):return k.casefold().split(';')[-1] in ('<primary>s','<control>s','ctrl+s')
def rules(labels,keys,table,norm,select):
    one=lambda hits:hits[0] if len(hits)==1 else None
    label=select(labels,table)
    return dict(label=label,repair=label if label is not None else one([i for i,v in enumerate(labels) if 'save' in table.get(norm(v),()) and save_key(keys[i])]),
                key=one([i for i in range(len(labels)) if save_key(keys[i])]))
def inner(out):
    from desktop import atspi,child
    from native_words import index,norm,select
    x=atspi()
    def items(app):
        bar,=[n for n in x.walk(app) if x.role(n)=='menu bar']
        return [(f'{i}.{j}',e) for i,m in enumerate(x.call(bar,'Accessible','GetChildren')) for j,e in enumerate(x.call(m,'Accessible','GetChildren')) if x.role(e) in ('menu item','check menu item','radio menu item')]
    rows,places=[],{}
    with child(['xfwm4','--compositor=off','--sm-client-disable'],stdout=sp.DEVNULL,stderr=sp.DEVNULL):
        for n,(lang,arm) in enumerate([(l,a) for a in ('default','remap') for l in ('C',*LANGS)]):
            home=Path.cwd()/str(n)
            conf=home/'.config/Mousepad'
            conf.mkdir(parents=True)
            if arm=='remap':(conf/'accels.scm').write_text(REMAP)
            files=[home/'one.txt',home/'other.txt']
            for f in files:f.write_text('old\n')
            row=dict(id=n+1,lang=lang,variant=arm)
            env=dict(os.environ,HOME=str(home),XDG_CONFIG_HOME=str(home/'.config'),LC_ALL='C.UTF-8' if lang=='C' else lang+'.UTF-8',LANGUAGE='')
            try:
                with child(['mousepad','--disable-server',str(files[0])],env=env,cwd=home,stdout=sp.DEVNULL,stderr=sp.DEVNULL) as p:
                    for _ in range(120):
                        time.sleep(.05)
                        try:
                            if (app:=x.app(p.pid)) and len(menu:=items(app))>30:break
                        except (x.Error,ValueError):pass
                    else:raise TimeoutError('menus')
                    labels=[x.name(e) for _,e in menu]
                    keys=[x.call(e,'Action','GetKeyBinding','(i)',0) for _,e in menu]
                    table=index('mousepad',lang,'/usr/share/locale','/nonexistent') if lang!='C' else {norm(v):{norm(v)} for v in labels if norm(v)}
                    row.update(labels=labels,keys=keys,picks=rules(labels,keys,table,norm,select))
                    if lang=='C':places=dict(paths=[a for a,_ in menu],save=[norm(v) for v in labels].index('save'),labels=labels)
                    # English menu position is a proxy for the truth. The saved file below is the real check.
                    row['structure_matches']=[a for a,_ in menu]==places['paths']
                    row['expected']=places['save'] if row['structure_matches'] else None
                    row['translated']=sum(a!=b for a,b in zip(labels,places['labels']))
                    row['verdict']={k:'held' if v is None else 'right' if v==row['expected'] else 'wrong' for k,v in row['picks'].items()}
                    text,=[e for e in x.walk(app) if x.role(e)=='text' and x.call(e,'Text','GetText','(ii)',0,-1).strip()=='old']
                    assert x.call(text,'EditableText','SetTextContents','(s)','new\n')
                    time.sleep(.1)
                    if row['picks']['repair'] is not None and row['verdict']['repair']=='right':
                        e=menu[row['picks']['repair']][1]
                        assert x.name(e)==labels[row['picks']['repair']]
                        row['reply']=x.call(e,'Action','DoAction','(i)',0)
                        time.sleep(.3)
                    row['disk']=[f.read_text() for f in files]
                row['result']='saved' if row['disk']==['new\n','old\n'] and 'reply' in row else 'held' if row['disk']==['old\n','old\n'] and 'reply' not in row else 'failed'
            except Exception as e:row.update(result='error',reason=repr(e))
            rows.append(row)
            print(row['id'],lang,arm,row['result'],row.get('verdict'),flush=True)
    Path(out).write_text(json.dumps(dict(languages=LANGS,mousepad=sp.check_output(['dpkg-query','-W','-f=${Version}','mousepad'],text=True),rows=rows),ensure_ascii=False))
if __name__=='__main__':
    if sys.argv[1]=='inner':inner(sys.argv[2])
    else:
        from desktop import private
        private(__file__,'inner',Path(sys.argv[1]).resolve())
