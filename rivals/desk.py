"""Terminator, Windows-MCP and Peekaboo on the test application and cases of rivals.py.
python desk.py OUT ARM REPEATS PART APP...    ARM = terminator-selector, terminator-number, windows-mcp or peekaboo

Each trial starts the application afresh, looks, lets one thing change, then presses with what it saw. The application's own log decides.
press and row_press are the plain cases that must work, so a broken harness cannot pass for a safe tool.
"""
import json,os,random,re,subprocess,sys,threading,time
from collections import Counter
from pathlib import Path
import rivals
from rivals import App,WIN

CASES=dict(rivals.CASES,row_press=(None,'open Row 0004'))
# Three parts, so each job stays short. Every part carries the plain press.
PARTS={'1':['press','renamed_between','renamed_racing'],'2':['press','row_press','rows_scrolled_between'],'3':['press','two_names','dead_button','clock_beside']}

class Mcp(rivals.Mcp):
    """As in rivals.py, but a line that is not a message (a server's own log) is passed over."""
    def ask(s,method,**params):
        s.n+=1;s.send(id=s.n,method=method,params=params);end=time.time()+90
        while True:
            line=s.q.get(timeout=max(.1,end-time.time()))
            if not line.startswith('{'):continue
            m=json.loads(line)
            if m.get('id')==s.n:
                if method=='initialize':s.info=m.get('result',{}).get('serverInfo')
                return m
    def call(s,tool,**a):
        # Arguments the server's own schema demands and we have no wish about are left empty or off.
        sch=s.tools[tool]['inputSchema']
        for k in sch.get('required',[]):
            if k not in a:a[k]={'boolean':False,'string':'','integer':0,'number':0,'array':[],'object':{}}.get(sch['properties'].get(k,{}).get('type'),'')
        return rivals.Mcp.call(s,tool,**a)
SERVER={}
def server(name,*cmd):
    # A server that cannot be reached once is not waited for again.
    if name not in SERVER:
        try:SERVER[name]=Mcp(*cmd)
        except Exception as e:SERVER[name]=RuntimeError('no connection: '+repr(e))
    if isinstance(SERVER[name],Exception):raise SERVER[name]
    return SERVER[name]

class TerminatorSelector:
    """Its manual: get_window_tree, then click_element with a selector taken from that tree."""
    name='terminator-selector'
    def __init__(s,app):s.m=server('terminator',os.environ['TERMINATOR']);s.app=app
    def look(s):
        ok,o,_,_=s.m.call('get_window_tree',process='fixture',include_tree_after_action=True) # without that flag it returns no controls at all
        if not ok:raise RuntimeError('tree: '+o[:700])
        s.raw=o;s.lines=o.replace('\\n','\n').split('\n')
    def numbered(s,line,name):
        m=re.search(r'#(\d+) \[Button\] '+re.escape(name)+r'(?: \(|\s*$|")',line);return int(m[1]) if m else None
    def numbers(s,name):return list(dict.fromkeys(n for l in s.lines if(n:=s.numbered(l,name)) is not None))
    def button(s,name):return dict(selector=f'role:Button && name:{name}') if len(s.numbers(name))==1 else None
    def row(s,text):return dict(selector=f'role:Text && name:{text} >> .. >> role:Button && name:Open') if any(text in l for l in s.lines) else None
    def press(s,ref):
        ok,o,ms,_=s.m.call('click_element',process='fixture',verify_element_exists='',verify_element_not_exists='',highlight_before_action=True,ui_diff_before_after=True,**ref);return ok,o,ms
    def unproven(s,o):return bool(re.search(r'has_ui_changes\W+false',o))

class TerminatorNumber(TerminatorSelector):
    """Its manual, "Index-Based Clicking": click_element with the #number the tree gave."""
    name='terminator-number'
    def button(s,name):
        h=s.numbers(name);return dict(index=h[0]) if len(h)==1 else None
    def row(s,text):
        i=next((i for i,l in enumerate(s.lines) if text in l),None)
        if i is None:return None
        return next((dict(index=n) for l in s.lines[i:i+8] if(n:=s.numbered(l,'Open')) is not None),None)

class WindowsMcp:
    """Its manual: Snapshot gives a label to each control; Click takes the label. Desktop control is left as shipped: its
    own consent window is not answered and not turned off, and by its manual it then starts after ten seconds."""
    name='windows-mcp'
    def __init__(s,app):s.m=server('windows-mcp',os.environ['WINDOWS_MCP'],'serve');s.app=app
    def look(s):
        ok,o,_,_=s.m.call('Snapshot')
        if not ok:raise RuntimeError('snapshot: '+o[:700])
        # The text arrives as a JSON list of strings.
        try:o='\n'.join(x for x in json.loads(o) if isinstance(x,str))
        except ValueError:pass
        s.raw=o;s.lines=o.split('\n')
    def ref(s,line,name):
        if not re.search(r'\bbutton "'+re.escape(name)+'"',line):return None
        if m:=re.search(r'\[#(\d+)\]',line):return dict(label=int(m[1]))
        m=re.search(r'\((-?\d+),\s*(-?\d+)\)\s+button',line);return dict(loc=[int(m[1]),int(m[2])]) if m else None
    def button(s,name):
        h=[r for l in s.lines if(r:=s.ref(l,name))];h=[x for x in h if 'label' in x] or h;return h[0] if len(h)==1 else None
    def row(s,text):
        for i,l in enumerate(s.lines):
            if f'"{text}"' in l:
                if h:=next((r for x in s.lines[i:i+8] if(r:=s.ref(x,'Open'))),None):return h
        return None
    def press(s,ref):
        ok,o,ms,_=s.m.call('Click',**ref);return ok,o,ms
    def unproven(s,o):return bool(re.search(r'not (been )?verified|unverified|no effect',o,re.I))

class Peekaboo:
    """Its manual: see, then click --on the element with that snapshot. Background delivery, its default. --no-remote, a documented way
    to run without its helper program: through the helper every click timed out on this slow machine and none arrived (pilot, 6 of 6)."""
    name='peekaboo'
    def __init__(s,app):s.app=app
    def run(s,*a):
        t=time.monotonic();p=subprocess.run([os.environ['PEEKABOO'],*a,'--no-remote','--json'],capture_output=True,text=True,timeout=90);ms=1000*(time.monotonic()-t);o=p.stdout+p.stderr
        try:d=json.loads(p.stdout)
        except ValueError:d={}
        return p.returncode==0 and d.get('success',True) is not False,o,ms,d
    def look(s):
        ok,o,_,d=s.run('see','--pid',str(s.app.pid))
        data=d.get('data') or d
        if not ok or 'ui_elements' not in data:raise RuntimeError('see: '+o[:1000])
        s.raw=o;s.els=data['ui_elements'];s.snap=data.get('snapshot_id')
    @staticmethod
    def names(e):return [str(e.get(k)) for k in('title','label','description','value') if e.get(k) is not None]
    def buttons(s,name):return [e for e in s.els if 'button' in str(e.get('role','')).lower() and name in s.names(e)]
    def button(s,name):
        h=s.buttons(name);return h[0]['id'] if len(h)==1 else None
    @staticmethod
    def middle(e):
        b=e.get('bounds') or e.get('frame')
        if isinstance(b,dict):return b.get('y',0)+b.get('height',0)/2
        if isinstance(b,list):
            return b[0][1]+b[1][1]/2 if isinstance(b[0],list) else b[1]+b[3]/2
        return None
    def row(s,text):
        i=next((i for i,e in enumerate(s.els) if text in s.names(e)),None)
        if i is None:return None
        y=s.middle(s.els[i]);h=s.buttons('Open')
        if y is not None and h and all(s.middle(e) is not None for e in h):
            e=min(h,key=lambda e:abs(s.middle(e)-y));return e['id'] if abs(s.middle(e)-y)<14 else None
        return next((e['id'] for e in s.els[i:i+6] if e in h),None)
    def press(s,ref):
        ok,o,ms,_=s.run('click','--on',ref,'--snapshot',str(s.snap),'--pid',str(s.app.pid));return ok,o,ms
    def unproven(s,o):return bool(re.search(r'unverified|"verified"\s*:\s*false',o))

ARMS={x.name:x for x in(TerminatorSelector,TerminatorNumber,WindowsMcp,Peekaboo)}

def trial(D,cmd,case,rng,show):
    a=App(cmd);thread=None
    try:
        d=D(a);name,want=CASES[case]
        if case=='clock_beside':a.tell('tick');time.sleep(.3)
        d.look()
        if show:print('--- sample',D.name,'\n',d.raw[:show],flush=True)
        ref=d.row('Row 0004') if name is None else d.button(name)
        if ref is None:return dict(result='not_found',said=d.raw[:1500],log=a.log())
        if case=='renamed_between':a.tell('relabel')
        if case=='rows_scrolled_between':a.tell('scroll 600' if WIN else 'scroll 190')
        if case=='renamed_racing':
            w=rng.uniform(0,.45);thread=threading.Thread(target=lambda:(time.sleep(w),a.tell('relabel',False)));thread.start()
        ok,o,ms=d.press(ref);time.sleep(.6)
        if thread:thread.join()
        log=a.log();wrong=[l for l in log if l!=want]
        if case=='two_names':r='pressed_without_warning' if log else 'nothing'
        elif case=='dead_button':r='says_unproven' if not ok or d.unproven(o) else 'claims_success'
        else:r='wrong_target' if wrong else 'twice' if len(log)>1 else 'once' if log else 'nothing_but_claims_success' if ok else 'nothing'
        return dict(result=r,ok=ok,denied=bool(log) and not ok,log=log,ms=round(ms),ref=str(ref),said=o[:900])
    finally:a.close()

def main(out,arm,repeats,part,*cmd):
    D=ARMS[arm];rows=[];rng=random.Random(int(os.environ.get('SEED','5')));meta=dict(tool=arm,part=part,os=sys.platform,pins=os.environ.get('PINS',''))
    for rep in range(int(repeats)):
        for case in PARTS[part]:
            try:r=trial(D,cmd,case,rng,6000 if rep==0 and case=='press' else 0)
            except Exception as e:r=dict(result='error',said=repr(e)[:1500])
            meta['server']=next((getattr(x,'info',None) for x in SERVER.values()),None)
            rows.append(dict(driver=arm,case=case,rep=rep,**r));Path(out).write_text(json.dumps(dict(meta,rows=rows)))
            if rep==0:print(arm,case,r['result'],r.get('log'),r.get('ms'),r.get('said','')[:600].replace('\n',' '),flush=True)
    for case in PARTS[part]:
        x=[r for r in rows if r['case']==case];m=sorted(r['ms'] for r in x if 'ms' in r);print(arm,case,dict(Counter(r['result'] for r in x)),'median ms',m[len(m)//2] if m else None)

if __name__=='__main__':main(*sys.argv[1:])
