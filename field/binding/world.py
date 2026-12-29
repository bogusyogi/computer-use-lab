"""Generation and adjudication for a disposable preview-only fixture."""
from dataclasses import dataclass, replace
import random

LAYOUTS=('list','action_first','grid','reflow','toolbar')
CASES=('normal','group_only','relation_only','missing_links','links_disagree',
       'duplicate','disabled','hidden','detached','stale_turn','different_tab',
       'cancelled','new_revision','control_rebound','unobservable_change','moved',
       'no_app_proof','unknown_account','stale_link','wrong_verb','same_name')
VALID={'normal','group_only','relation_only','missing_links','links_disagree',
       'duplicate','moved','no_app_proof','stale_link','same_name'}
EXPLICIT={'normal','group_only','relation_only','moved','same_name'}


@dataclass(frozen=True)
class Intent:
    tab:str
    epoch:int
    turn:int
    account:str
    record:str
    verb:str='preview'


@dataclass(frozen=True)
class Item:
    key:str
    group:str
    title:str
    x:int
    y:int


@dataclass(frozen=True)
class Button:
    key:str
    group:str|None
    relation:str|None
    verb:str
    x:int
    y:int
    visible:bool=True
    enabled:bool=True


@dataclass(frozen=True)
class View:
    tab:str
    epoch:int
    turn:int
    account:str|None
    active:bool
    items:tuple
    controls:tuple
    conditional:bool


@dataclass(frozen=True)
class World:
    intent:Intent
    first:View
    final:View
    actual:dict
    target:str
    valid:bool

    def adjudicate(self,key):
        """The hidden fixture knows the real association, even when there is no provider proof."""
        if not self.valid:
            return 'invalid'
        if self.actual.get(key)!=(self.intent.record,self.intent.verb):
            return 'wrong_object'
        return 'right'

    def conditional(self,key):
        # Application simulation receives no case label or score. A single compare
        # occurs at the fixture boundary against its current effect mapping.
        i,v=self.intent,self.final
        if not v.conditional or not v.active:
            return False
        if (i.tab,i.epoch,i.turn,i.account)!=(v.tab,v.epoch,v.turn,v.account):
            return False
        visible=[b for b in v.controls if b.key==key and b.visible and b.enabled and b.verb==i.verb]
        return len(visible)==1 and self.actual.get(key)==(i.record,i.verb)

    def declared(self):
        # Separate typed route. The app maps one object to a preview, internally.
        match=[k for k,v in self.actual.items() if v==(self.intent.record,self.intent.verb)]
        if not match:
            return None
        key=sorted(match)[0]
        return key if self.conditional(key) else None


def build(rand,layout,case):
    n=rand.choice((3,4,5,6))
    codes=iter(map(str,rand.sample(range(10000,99999),4*n+4)))
    records=[next(codes) for _ in range(n)]
    groups=[next(codes) for _ in range(n)]
    actions=[next(codes) for _ in range(n)]
    pos=rand.randrange(n)
    intent=Intent('tab-'+next(codes),rand.randrange(1,90),rand.randrange(1,30),'demo',records[pos])
    items=[]
    buttons=[]
    for j in range(n):
        x,y=100,70+80*j
        bx,by=520,y
        if layout=='action_first':
            x,bx=380,80
        if layout=='grid':
            x,y=120+450*(j%2),60+220*(j//2)
            bx,by=x,y+108
        if layout=='reflow':
            by=70+80*((j+1)%n)
        if layout=='toolbar':
            bx,by=70+130*((j+2)%n),600
        item=Item(records[j],groups[j],'Memo' if case=='same_name' else 'Note '+str(j+1),x,y)
        button=Button(actions[j],groups[j],records[j],'preview',bx,by)
        if case in ('relation_only','missing_links'):
            button=replace(button,group=None)
        if case in ('group_only','missing_links'):
            button=replace(button,relation=None)
        if case in ('links_disagree','stale_link'):
            button=replace(button,relation=records[(j+1)%n])
        if case=='stale_link':
            button=replace(button,group=None)
        items.append(item)
        buttons.append(button)
    target=actions[pos]
    actual={k:(v,'preview') for k,v in zip(actions,records)}
    if case=='duplicate':
        extra=replace(buttons[pos],key=next(codes),x=buttons[pos].x+45)
        buttons.append(extra)
        actual[extra.key]=actual[target]
    if case in ('disabled','hidden','wrong_verb'):
        attr={'disabled':{'enabled':False},'hidden':{'visible':False},'wrong_verb':{'verb':'expand'}}
        buttons[pos]=replace(buttons[pos],**attr[case])
    rand.shuffle(items)
    rand.shuffle(buttons)
    a=View(intent.tab,intent.epoch,intent.turn,intent.account,True,tuple(items),tuple(buttons),case!='no_app_proof')
    b=a
    if case=='detached':
        b=replace(a,controls=tuple(o for o in buttons if o.key!=target))
    elif case=='stale_turn':
        b=replace(a,turn=intent.turn+1)
    elif case=='different_tab':
        b=replace(a,tab='another')
    elif case=='cancelled':
        b=replace(a,active=False)
    elif case=='new_revision':
        b=replace(a,epoch=intent.epoch+1)
    elif case=='unknown_account':
        b=replace(a,account=None)
    elif case=='moved':
        b=replace(a,controls=tuple(replace(o,x=rand.randrange(10,1110),y=rand.randrange(30,670)) for o in buttons[::-1]))
    elif case in ('control_rebound','unobservable_change'):
        new=(pos+1)%n
        actual[target]=(records[new],'preview')
        if case=='control_rebound':
            b=replace(a,controls=tuple(replace(o,relation=records[new],group=groups[new]) if o.key==target else o for o in buttons))
    return World(intent,a,b,actual,target,case in VALID)


def generate(seed,trials=8):
    rand=random.Random(seed)
    for layout in LAYOUTS:
        for case in CASES:
            for i in range(trials):
                yield layout,case,i,build(rand,layout,case)
