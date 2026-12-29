"""Public AT-SPI observer for the two synthetic tabs. No input outside a matched fixture body."""
from dataclasses import dataclass
import time
from diagnostic import bus,require_private
from provider import TITLE,LABEL,SITE,URL
from gi.repository import Gio, GLib

PREFIX='org.a11y.atspi.'
ACCESS=PREFIX+'Accessible'
REG=PREFIX+'Registry'
ORIGIN=(REG,'/org/a11y/atspi/accessible/root')
PROPS='org.freedesktop.DBus.Properties'
ACTIVE,ENABLED,FOCUSED,SELECTED,SENSITIVE,SHOWING,VISIBLE=1,8,12,23,24,25,30


def has(word,*bits):
    return all(word & (1<<b) for b in bits)


class Incomplete(Exception):
    """A required fact could not be observed."""


@dataclass
class Facts:
    frame:tuple
    tab:tuple
    doc:tuple
    field:tuple
    item:tuple
    action:int
    observed:dict


class Observer:
    def __init__(self):
        require_private()
        self.c=bus()
        self.events=[]
        self.calls=0
        self.path=None
        if self.children(ORIGIN):raise RuntimeError('expected an empty registry')
        self.c.signal_subscribe(None,PREFIX+'Event.Object',None,None,None,Gio.DBusSignalFlags.NONE,self.signal,None)
        self.call((REG,'/org/a11y/atspi/registry'),REG,'RegisterEvent',GLib.Variant('(sass)',('object:',[],'')))

    def call(self,item,api,name,args=None):
        self.calls+=1
        reply=self.c.call_sync(*item,api,name,args,None,Gio.DBusCallFlags.NONE,2200,None)
        values=reply.unpack()
        return values[0] if values else None

    def signal(self,connection,owner,path,interface,member,params,user):
        if member=='StateChanged':
            name,value=params.unpack()[:2]
            if name in ('focused','selected','active','enabled','defunct'):
                self.events.append(((owner,path),name,int(value)))

    def flush(self):
        loop=GLib.MainContext.default()
        while loop.pending():loop.iteration(False)
        old=self.events
        self.events=[]
        return old

    def children(self,x):return self.call(x,ACCESS,'GetChildren')
    def role(self,x):return self.call(x,ACCESS,'GetRoleName')
    def prop(self,x,api,k):return self.call(x,PROPS,'Get',GLib.Variant('(ss)',(api,k)))
    def name(self,x):return self.prop(x,ACCESS,'Name')
    def state(self,x):return self.call(x,ACCESS,'GetState')[0]
    def data(self,x):return self.call(x,ACCESS,'GetAttributes')
    def steps(self,x):
        api=PREFIX+'Action'
        count=self.prop(x,api,'NActions')
        if count>8:raise Incomplete('actions')
        return [i for i in range(count) if self.call(x,api,'GetName',GLib.Variant('(i)',(i,)))=='press']

    def locate(self):
        apps=self.children(ORIGIN)
        if len(apps)!=1:raise Incomplete('applications')
        app=apps[0]
        frames=[f for f in self.children(app) if self.role(f)=='frame' and self.data(f).get('class')=='BrowserRootView']
        if len(frames)!=1:raise Incomplete('frames')
        root=frames[0]
        possible=self.path
        if possible and possible[0]==root:
            # Every edge up to the document and tab containers has to be current.
            paths=possible[1:]
            bounds={}
            if all(b in (bounds[a] if a in bounds else bounds.setdefault(a,self.children(a)))
                   for p in paths for a,b in zip(p,p[1:])):
                return root,paths[0][-1],paths[1][-1],True
        docs=[]
        tabs=[]
        stack=[(root,)]
        count=0
        while stack:
            path=stack.pop()
            for item in self.children(path[-1]):
                count+=1
                if count>600 or len(path)>22:raise Incomplete('walk')
                role=self.role(item)
                if role=='document web' and self.name(item)==TITLE:docs.append(path)
                elif role=='page tab list' and has(self.state(item),SHOWING):tabs.append(path+(item,))
                elif role in ('panel','internal frame','root pane','filler','scroll pane'):stack.append(path+(item,))
        if len(docs)!=1 or len(tabs)!=1:raise Incomplete('containers')
        self.path=(root,docs[0],tabs[0])
        return root,docs[0][-1],tabs[0][-1],False

    def read(self,*,require_titles=True):
        frame,body,bar,warm=self.locate()
        visible_frame=self.state(frame)
        tab_rows=[x for x in self.children(bar) if self.role(x)=='page tab' and (not require_titles or self.name(x)==TITLE)]
        chosen=[(i,t) for i,t in enumerate(tab_rows) if has(self.state(t),SELECTED)]
        if len(tab_rows)!=2 or len(chosen)!=1:raise Incomplete('tab count')
        index,tab=chosen[0]
        documents=[x for x in self.children(body) if self.role(x)=='document web' and self.name(x)==TITLE]
        if len(documents)!=1:raise Incomplete('document count')
        doc=documents[0]
        attributes=self.call(doc,PREFIX+'Document','GetAttributes')
        uri=attributes.get('URI','')
        if uri not in (URL,SITE+'right',SITE+'replacement'):raise Incomplete('document owner')
        stack=self.children(doc)
        field=None
        controls=[]
        selected=[]
        n=0
        while stack:
            node=stack.pop()
            n+=1
            if n>38 or node[0]!=doc[0]:raise Incomplete('scope')
            role=self.role(node)
            if role in ('entry','button'):
                tag=self.data(node).get('id','')
                state=self.state(node)
                if has(state,FOCUSED):selected.append(tag)
                if role=='entry' and tag=='editor' and self.name(node)=='Working draft':field=node
                if role=='button' and tag=='north' and self.name(node)==LABEL:
                    usable=has(state,ENABLED,SENSITIVE,SHOWING,VISIBLE)
                    controls.append((node,usable,self.steps(node)))
            else:
                stack.extend(self.children(node))
        item,enabled,press=controls[0] if len(controls)==1 else (None,False,[])
        action=press[0] if len(press)==1 else None
        public=dict(selected=index,front=has(visible_frame,ACTIVE),show=has(visible_frame,SHOWING,VISIBLE),
                    doc=uri[len(SITE):],focus=selected,field=bool(field),count=len(controls),
                    enabled=enabled,press=action is not None,walk=not warm)
        return Facts(frame,tab,doc,field,item,action,public)

    def activate(self,facts):
        # Only this fictional document and its in-memory receipt button can be acted on.
        v=facts.observed
        if v['doc']!='left' or not (v['enabled'] and v['press'] and v['count']==1):
            raise RuntimeError('out-of-fixture target')
        return self.call(facts.item,PREFIX+'Action','DoAction',GLib.Variant('(i)',(facts.action,)))


def compare(first,now,events):
    v=now.observed
    old=first.observed
    v.update(frame_same=first.frame==now.frame,tab_same=first.tab==now.tab,
             doc_same=first.doc==now.doc,field_same=first.field==now.field,item_same=first.item==now.item)
    lost_tab=sum(1 for x,k,t in events if x==first.tab and k=='selected' and t==0)
    lost_field=sum(1 for x,k,t in events if x==first.field and k=='focused' and t==0)
    meta=dict(lost_tab=lost_tab,lost_field=lost_field,total=len(events),
              any_lost_tab=sum(1 for x,k,t in events if k=='selected' and t==0),
              any_lost_focus=sum(1 for x,k,t in events if k=='focused' and t==0))
    reason=next((kind for kind,valid in (
        ('frame',v['frame_same'] and v['front'] and v['show']),
        ('tab',v['tab_same'] and v['selected']==old['selected']),
        ('document',v['doc_same'] and v['doc']=='left'),
        ('focus',v['field_same'] and v['focus']==['editor']),
        ('control',v['count']==1 and v['enabled'] and v['press'])) if not valid),None)
    return reason,meta
