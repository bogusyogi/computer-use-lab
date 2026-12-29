"""Candidate resolution only. The reader has no effects and never consumes expected answers."""
from dataclasses import dataclass,replace
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'pointing'),str(HERE.parent/'visits')]
from relations import refine
from sources import point
from resolve import Scope,Question,Control,History,Visit,View,Request,candidate,unpack

ORDER={s:i+1 for i,s in enumerate('first second third fourth fifth sixth seventh eighth ninth tenth'.split())}
COUNT={s:i+1 for i,s in enumerate('one two three four five six seven eight nine ten'.split())}
DIRECTIONS={'left','top','start','right','bottom','end'}
BACK={'right','bottom','end'}
REPAIR=r"\b(?:no wait|scratch that|actually|i meant|i mean|make that|correction|rather|sorry|wait|no)\b"
WHEN=r'\b(?:clicked|tapped|picked|chose|viewed|visited|opened|selected|touched|had on|my (?:\w+ )?choice)\b'


@dataclass(frozen=True)
class Intent:
    mode:str
    rank:int|None=None
    label:str|None=None


def normalize(x):
    return ' '.join(re.findall(r"[a-z0-9']+",x.lower().replace('’',"'")))


def ascending(t):
    ref=re.search(r'\bfrom (?:the )?(?:very |far )?(right|bottom|end|top|start|left)\b',t)
    if ref:return ref[1] not in BACK
    return None


def ordinal(t):
    found=[ORDER[w] for w in t.split() if w in ORDER]
    if len(found)==1:return found[0]
    if len(found)>1:return None
    count=re.search(r'\b(?:number|item|option|result|image|picture|tab|link|video) (one|two|three|four|five|six|seven|eight|nine|ten)\b',t)
    if count:return COUNT[count[1]]
    return None


def parse(words):
    text=normalize(words)
    if re.search(r"\b(?:can't remember|cannot remember|not sure|no idea|don't know)\b",text):return Intent('ask')
    if re.search(r"\b(?:neither|except|not|without|don't|haven't|never|instead of|maybe)\b",text):
        return None
    named=re.fullmatch(r'(?:the )?(?:image|tab|link|video|picture) named (.+)',text)
    if named:return Intent('title',label=named[1])
    parts=re.split(REPAIR,text)
    t=parts[-1].strip()
    if len(parts)>1:
        if not t:return Intent('ask')
        if re.fullmatch(r'from (?:the )?(?:very )?(?:left|right|top|bottom|start|end)',t):
            amount=ordinal(parts[-2])
            if amount is None:return Intent('ask')
            return Intent('screen',amount if ascending(t) else -amount)
    if not t:return None
    rank=ordinal(t)
    if re.search(r'\bprevious (?:different|distinct) (?:one|item)\b',t):return Intent('distinct',-1)
    if re.fullmatch(r'(?:the )?previous one(?: please)?',t):return Intent('prior',-1)
    if re.search(r'\b(?:before|after) (?:the )?(?:very )?(?:last|final)(?: one)?$',t):
        if 'before' in t:return Intent('screen',-2)
    side=re.search(r'\b(before|after) (?:that|this|it|the one i just did)(?: one)?$',t)
    if side:return Intent('relative',1 if side[1]=='after' else -1)
    if re.search(r'\b(?:was on before this|just came from|on previously)\b',t):return Intent('distinct',-1)
    if re.search(r'\b(?:a second ago|just before scrolling)\b',t) and re.search(r'\b(?:had|clicked|opened|visited)\b',t):
        return Intent('visit',-1)
    if re.search(WHEN,t):
        if re.search(r'\b(?:begin with|from the very start|at the start)\b',t):return Intent('visit',1)
        if rank and re.search(r'\b(?:to|from) (?:the )?last\b',t):return Intent('visit',-rank)
        if re.search(r'\b(?:most recently|last|latest|recently)\b',t):return Intent('visit',-1)
        if rank:return Intent('visit',rank)
        return None
    if any(v in t.split() for v in ('purple','blue','red','white','black','green','largest','tallest','smallest','biggest')):
        return None
    delta=re.search(r'\b(one|two|three|four|five|six|seven|eight|nine|ten) in from (?:the )?(left|right|top|bottom)\b',t)
    if delta:return Intent('screen',(COUNT[delta[1]]+1)*(-1 if delta[2] in BACK else 1))
    if re.search(r'\b(?:bottom|last|end)(?: \w+)? but one\b|\bpenultimate\b',t):
        return Intent('screen',-2)
    if re.search(r'\b(?:to|from) (?:the )?last\b',t) and rank:return Intent('screen',-rank)
    if rank and (ascending(t) is not None or len(parts)>1 or re.fullmatch(
            r'(?:show |open |jump to |the )?(?:the )?(?:(?:image|tab|link|video|picture) )?(?:number )?(?:\w+)(?: (?:image|tab|link|video|picture|one))?',t)):
        return Intent('screen',-rank if ascending(t) is False else rank)
    if re.fullmatch(r'(?:the )?(?:last|final)(?: (?:one|image|tab|link|video|picture|photo))?',t):
        return Intent('screen',-1)
    return None


def load_state(row):
    scope=Scope('lab','palette','page','current','gallery','attempt')
    q=Question(scope,'choose',0,100)
    ids=tuple('object-'+str(o['n']) for o in row['screen'])
    controls=tuple(Control('preview-'+rid,rid,'view',True) for rid in ids)
    view=View(q,ids,controls,True,True)
    visits=tuple(Visit(scope,k,'visit','object-'+str(x['n']),True)
                 for k,x in enumerate((e for e in row['before'] if e['did']=='click'),1))
    return view,History(visits,len(visits),True,100)


def resolve(intent,row,a,b,h):
    if intent.mode=='ask':return 'ask'
    if intent.mode=='absent':return 'hold'
    if not a.complete or not b.complete or a.question!=b.question:return 'hold'
    mode=intent.mode
    rank=intent.rank
    if mode=='title':
        found=[i for i,o in enumerate(row['screen'],1) if normalize(o['text'])==normalize(intent.label)]
        if len(found)!=1:return 'ask'
        rank,mode=found[0],'screen'
    if mode in ('visit','prior','relative','distinct'):
        events=unpack(h,a.question.scope,2)
        if not events or any(e not in a.order or e not in b.order for e in events):return 'hold'
        if mode in ('prior','distinct'):
            prior=next((k for k in range(len(events)-1,0,-1) if events[k-1]!=events[-1]),None)
            if not prior:return 'ask'
            if mode=='prior':
                if not a.ordered or not b.ordered:return 'hold'
                if a.order!=b.order:return 'hold'
                i=a.order.index(events[-1])
                if not i or a.order[i-1]!=events[prior-1]:return 'ask'
            rank,mode=prior,'visit'
        elif mode=='relative':
            if not a.ordered or not b.ordered:return 'hold'
            i=a.order.index(events[-1])
            if b.order.index(events[-1])!=i:return 'hold'
            rank,mode=i+1+rank,'screen'
        elif rank is not None and rank<0:
            rank=len(events)+1+rank
    if mode=='screen' and rank is not None and rank<0:
        if len(a.order)!=len(b.order):return 'hold'
        rank=len(a.order)+1+rank
    req=Request(a.question,mode,rank)
    answer=candidate(req,a,b,h,2)
    return int(answer.record.split('-')[-1]) if answer.reason=='candidate' else 'hold'


def decide(row,method,operation=None,views=None):
    if method=='typed':intent=operation
    elif method=='language':intent=parse(row['said'])
    else:intent=None
    if intent:
        if views is None:
            a,h=load_state(row)
            views=(a,a,h)
        return resolve(intent,row,*views),intent.mode
    answer,detail=point.code(row)
    if method!='rule':answer,detail=refine(row,answer)
    return answer,'fallback-'+detail
