"""The model turns the sentence into a small instruction, and code finds the thing on the screen.

python3 -B translate.py JSONL OUT ARM [PORT]        Format: POINT-SPEC.md
hear  = the model gets the sentence and what kinds of things are there, not the list
see   = the model gets the list as well, so it can match a topic to the words on the screen
clues-hear, clues-see = the same, but the model lists only the clues that were said. Small models left most of the full form empty
The model never names the thing. It fills in the form below; find() applies it. Anything but one survivor is a question.
"""
import json,re,sys,time
from collections import Counter
from pathlib import Path
from urllib.request import Request,urlopen
from point import COLOURS,KIND,STOP,about,code,cx,cy,words
E=lambda *v:dict(enum=list(v))
REL='none above below left_of right_of next_to after before'.split()
FORM=dict(
    unsure=dict(type='boolean'),
    kind=E('any',*KIND),colour=E('any',*COLOURS),named=dict(type='string',maxLength=60),
    not_kind=E('none',*KIND),not_colour=E('none',*COLOURS),not_named=dict(type='string',maxLength=60),
    not_the_last_click=dict(type='boolean'),go_back_to=E('none','first_click','click_before_last','last_click'),
    relation=E(*REL),to=E('none','last_click','thing'),to_kind=E('any',*KIND),to_colour=E('any',*COLOURS),to_named=dict(type='string',maxLength=60),
    size=E('any','biggest','smallest','tallest','widest'),across=E('any','left','middle','right'),down=E('any','top','middle','bottom'),
    count=dict(type='integer',minimum=0,maximum=9),count_from=E('start','end','left','right','top','bottom'))
BLANK=dict(unsure=False,kind='any',colour='any',named='',not_kind='none',not_colour='none',not_named='',not_the_last_click=False,go_back_to='none',relation='none',to='none',to_kind='any',to_colour='any',to_named='',size='any',across='any',down='any',count=0,count_from='start')
TELL='''A person points at one thing on a page with words. Do not say which thing it is. Fill in the form with only the clues in their words. Leave everything they did not say at its default (any, none, "", 0, false).
unsure: they say they cannot remember or do not know, or would take any of several ("one of these").
kind, colour, named: what the thing itself is. named: the words that tell it apart by its text or topic, never words such as "one", "button" or "third".
not_kind, not_colour, not_named: what they rule out ("not the green one").
not_the_last_click: they reject what was just clicked, or say "other", "another", "wrong one".
go_back_to: they mean something they clicked earlier.
relation, to: where it is compared with another thing ("under the picture", "the next one" is after last_click). to_kind, to_colour, to_named describe that other thing.
size, across, down: "the big one", "on the left", "at the top".
count, count_from: "third from the right" is 3 from right. "The last" is 1 from end. "Second to last" is 2 from end. "The first" is 1 from start.
If they correct themselves, only the last version counts.'''
SHOW=[('no the other video',dict(kind='video',not_the_last_click=True)),
      ('the third picture from the right',dict(kind='image',count=3,count_from='right')),
      ('not the green one, the button under the invoice',dict(kind='button',not_colour='green',relation='below',to='thing',to_named='invoice')),
      ('the next one down',dict(relation='after',to='last_click')),
      ('the first, no sorry, the last one about whales',dict(named='whales',count=1,count_from='end')),
      ('just bin one of them',dict(unsure=True)),
      ('the small blue link at the top right',dict(kind='link',colour='blue',size='smallest',across='right',down='top'))]
one=lambda *p:dict(type='array',minItems=len(p),maxItems=len(p),prefixItems=[x if isinstance(x,dict) else dict(const=x) for x in p])
TEXT=dict(type='string',maxLength=60);K,CO,SIDE,N=E(*KIND),E(*COLOURS),FORM['count_from'],dict(type='integer',minimum=1,maximum=9)
CLUES=dict(type='array',minItems=1,maxItems=5,items=dict(anyOf=[one('count',N,SIDE),one('across',E('left','middle','right')),one('down',E('top','middle','bottom')),one('size',E('biggest','smallest','tallest','widest')),one('where',E(*REL[1:]),TEXT),one('kind',K),one('colour',CO),one('about',TEXT),one('not',TEXT),one('other'),one('clicked',E('first_click','click_before_last','last_click')),one('unsure')]))
TELL2='''A person points at one thing on a page with words. Do not say which thing it is. List every clue in their words, and only those.
["count",3,"right"] third from the right. The first is ["count",1,"start"], the last ["count",1,"end"], last but one ["count",2,"end"], second from the bottom ["count",2,"bottom"]
["across","left"], ["down","top"] where it stands on the page. The middle is ["across","middle"] or ["down","middle"]
["size","biggest"] also smallest, tallest, widest
["where","below","the map"] where it is compared with another thing: above, below, left_of, right_of, next_to, after, before. The other thing is described in their words, or "it" for what was just clicked. The next one is ["where","after","it"], the previous one ["where","before","it"]
["kind","image"], ["colour","green"], ["about","whales"] what it is, its colour, its text or topic
["not","the green one"] what they rule out
["other"] they reject what was just clicked, or say other, another, wrong one
["clicked","first_click"] they mean something they clicked earlier
["unsure"] they do not know which, or any of several will do
If they correct themselves, only the last version counts.'''
SHOW2=[('no the other video','[["other"],["kind","video"]]'),('the third picture from the right','[["kind","image"],["count",3,"right"]]'),('not the green one, the button under the invoice','[["not","the green one"],["kind","button"],["where","below","the invoice"]]'),
       ('the next one down','[["where","after","it"]]'),('the first, no sorry, the last one about whales','[["about","whales"],["count",1,"end"]]'),('just bin one of them','[["unsure"]]'),('the small blue link at the top right','[["size","smallest"],["kind","link"],["colour","blue"],["across","right"],["down","top"]]'),
       ('take me back to the one I had open before this','[["clicked","click_before_last"]]'),('whatever is left of the red file','[["where","left_of","the red file"]]'),('that recipe with the lentils','[["about","recipe lentils"]]')]
def described(t):
    """Words for another thing, split into kind, colour and the rest."""
    k=next((k for k,v in KIND.items() if re.search(rf'\b(?:{v})\b',t.lower())),'any');co=next((w for w in words(t) if w in COLOURS),'any')
    return k,co,' '.join(w for w in words(t) if w not in STOP and w!=co and not re.fullmatch(KIND.get(k,'-'),w))
# Words that make the other thing a place of its own: "the file just above the recipe", "the next one".
NESTED=r'\b(?:next|previous|other|first|second|third|fourth|fifth|last|above|below|under|after|before|left|right|top|bottom|middle)\b'
def form(clues,c=None):
    f=dict(BLANK)
    for x in clues:
        a=x[0]
        if a=='count':f['count'],f['count_from']=x[1],x[2]
        elif a in('across','down','size','kind','colour'):f[a]=x[1]
        elif a=='about':f['named']=(f['named']+' '+x[1]).strip()
        elif a=='not':
            k,co,n=described(x[1])
            if (k,co,n)==('any','any',''):f['not_the_last_click']=True
            else:f['not_kind'],f['not_colour'],f['not_named']=k if k!='any' else 'none',co if co!='any' else 'none',n
        elif a=='other':f['not_the_last_click']=True
        elif a=='clicked':f['go_back_to']=x[1]
        elif a=='unsure':f['unsure']=True
        elif a=='where':
            k,co,n=described(x[2]);f['relation'],f['to_said']=x[1],x[2]
            if (k,co,n)==('any','any','') and not re.search(NESTED,x[2].lower()):f['to']='last_click'
            else:f['to'],f['to_kind'],f['to_colour'],f['to_named']='thing',k,co,n
    return f
def beside(a,P):
    """The nearest by the gap between edges, if it is close and nothing else is as close. A button often sits just under its picture."""
    gap=lambda o:max(o['x']-a['x']-a['w'],a['x']-o['x']-o['w'],0)+max(o['y']-a['y']-a['h'],a['y']-o['y']-o['h'],0)
    S=sorted(P,key=gap);return S[:1] if S and gap(S[0])<=60 and (len(S)<2 or gap(S[1])>gap(S[0])+8) else []
def find(f,c):
    f={**BLANK,**f};L=c['screen'];by={o['n']:o for o in L};clicks=[b['n'] for b in c['before'] if b['did']=='click'];last=clicks[-1] if clicks else None
    if f['unsure']:return 'ask'
    def fits(o,kind,colour):return kind in('any','none',o['kind']) and colour in('any','none',o['colour'])
    def named(t,P):
        # A text copied whole from the screen wins. Otherwise the most words in common.
        same=[o for o in P if words(o['text'])==words(t)]
        if same:return same
        w=[x for x in words(t) if x not in STOP] or words(t);s=[(sum(about(x,o['text']) for x in w),o) for o in P];top=max((a for a,_ in s),default=0);return [o for a,o in s if a==top] if top else []
    if f['go_back_to']!='none':
        if not clicks:return 'ask'
        earlier=[n for n in clicks if n!=last]
        return clicks[0] if f['go_back_to']=='first_click' else last if f['go_back_to']=='last_click' else earlier[-1] if earlier else 'ask'
    C=[o for o in L if fits(o,f['kind'],f['colour'])]
    if f['not_kind']!='none' or f['not_colour']!='none' or f['not_named'].strip():
        out=[o for o in L if fits(o,f['not_kind'],f['not_colour'])];out=named(f['not_named'],out) if f['not_named'].strip() else out;C=[o for o in C if o not in out]
    if f['named'].strip():C=named(f['named'],C)
    if f['not_the_last_click'] and last:
        C=[o for o in C if o['n']!=last]
        if f['kind']=='any' and any(o['kind']==by[last]['kind'] for o in C) and not f['named'].strip() and f['relation']=='none':C=[o for o in C if o['kind']==by[last]['kind']]
    if f['relation']!='none':
        if f['to']=='thing':
            A=[o for o in L if fits(o,f['to_kind'],f['to_colour'])];A=named(f['to_named'],A) if f['to_named'].strip() else A
            if f.get('to_said') and (len(A)!=1 or re.search(NESTED,f['to_said'].lower())):
                # "Delete the third one down": the other thing is itself pointed at. The buttons are not what is counted.
                rest=[o for o in L if f['kind']=='any' or o['kind']!=f['kind']];n,_=code(dict(c,screen=[dict(o,n=i+1) for i,o in enumerate(rest)],before=[dict(b,n=[o['n'] for o in rest].index(b['n'])+1) if b['did']=='click' else b for b in c['before'] if b['did']!='click' or b['n'] in[o['n'] for o in rest]],said=f['to_said']));A=[rest[n-1]] if n!='ask' else []
        else:A=[by[last]] if last else []
        if len(A)!=1:return 'ask'
        a=A[0];C=[o for o in C if o is not a];r=f['relation'];col=lambda o:abs(cx(o)-cx(a))<max(o['w'],a['w'])*.6+20;row=lambda o:abs(cy(o)-cy(a))<max(o['h'],a['h'])*.6+8
        C={'above':lambda:sorted([o for o in C if cy(o)<a['y'] and col(o)],key=lambda o:-cy(o))[:1],'below':lambda:sorted([o for o in C if cy(o)>a['y']+a['h'] and col(o)],key=cy)[:1],
           'left_of':lambda:sorted([o for o in C if cx(o)<cx(a) and row(o)],key=lambda o:-cx(o))[:1],'right_of':lambda:sorted([o for o in C if cx(o)>cx(a) and row(o)],key=cx)[:1],
           'next_to':lambda:[o for o in C if row(o) and abs(o['n']-a['n'])==1] or [o for o in C if row(o)] or beside(a,C),'after':lambda:[o for o in C if o['n']>a['n']][:1],'before':lambda:[o for o in C if o['n']<a['n']][-1:]}[r]()
    if f['size']!='any' and len(C)>1:
        g={'biggest':lambda o:o['w']*o['h'],'smallest':lambda o:1/(o['w']*o['h']),'tallest':lambda o:o['h']/o['w'],'widest':lambda o:o['w']/o['h']}[f['size']];top=max(map(g,C));C=[o for o in C if g(o)*1.25>top]
    n=f['count'];far=f['count_from']
    if len(C)>1:
        def place(P,g,w,lo,hi):
            v=[g(o) for o in C];t=.12*(max(v)-min(v))+6
            if w=='any' or max(v)-min(v)<=12:return P
            if w=='middle':
                s=sorted({round(x) for x in v});m=s[len(s)//2] if len(s)%2 else None;return [o for o in P if m is not None and abs(g(o)-m)<=t]
            e=min(v) if w==lo else max(v);return [o for o in P if abs(g(o)-e)<=t]
        P=place(place(C,cx,f['across'],'left','right'),cy,f['down'],'top','bottom')
        # "The second one on the left" counts within the left; "third from the right" does not mean the right-hand column.
        if not n or len(P)>=n:C=P
    if n:
        C=sorted(C,key={'left':cx,'right':lambda o:-cx(o),'top':cy,'bottom':lambda o:-cy(o),'start':lambda o:o['n'],'end':lambda o:-o['n']}[far]);C=C[n-1:n]
    return C[0]['n'] if len(C)==1 else 'ask'
def prompt(c,see,clues=False):
    L=c['screen'];b='; '.join(x['did']+(f" {x['n']}" if 'n' in x else '') for x in c['before']) or 'nothing'
    here='On the screen:\n'+'\n'.join(f"{o['n']}: {o['colour']} {o['kind']} \"{o['text']}\"" for o in L)+'\nCopy the text from the screen into named when their words mean that thing.' if see else 'On the screen: '+', '.join(f'{v} {k}' for k,v in Counter(o['kind'] for o in L).items())
    if clues:here=here.replace('into named','into about')
    m=[dict(role='system',content=TELL2 if clues else TELL)]
    for said,f in SHOW2 if clues else SHOW:m+=[dict(role='user',content='The person says: '+said),dict(role='assistant',content=f if clues else json.dumps({**BLANK,**f}))]
    m.append(dict(role='user',content=f"{here}\nJust done: {b}\nThe person says: {c['said']}"))
    return m
def write(port,c,see,clues=False):
    m=prompt(c,see,clues)
    s=CLUES if clues else dict(type='object',properties=FORM,required=list(FORM),additionalProperties=False)
    r=json.loads(urlopen(Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(dict(temperature=0,max_tokens=300,messages=m,response_format=dict(type='json_schema',json_schema=dict(name='a',schema=s)))).encode(),{'Content-Type':'application/json'}),timeout=600).read())
    x=json.loads(r['choices'][0]['message']['content']);return form(x) if clues else x
def main(src,out,arm,port='8080'):
    rows=[]
    for l in Path(src).read_text().splitlines():
        if not l.strip():continue
        c=json.loads(l);t=time.monotonic()
        try:f=write(port,c,arm.endswith('see'),arm.startswith('clues'));got=find(f,c)
        except (ValueError,KeyError) as e:f,got=dict(error=str(e)[:200]),'ask'
        r='right' if got==c['want'] else 'asked_needlessly' if got=='ask' else 'guessed' if c['want']=='ask' else 'wrong_thing'
        rows.append(dict(id=c['id'],said=c['said'],want=c['want'],got=got,how='form',result=r,ms=round(1000*(time.monotonic()-t),2),form={k:v for k,v in f.items() if v!=BLANK.get(k)}))
    Path(out).write_text(json.dumps(dict(arm=arm,rows=rows)))
    print(arm,len(rows),dict(Counter(r['result'] for r in rows)),'median ms',sorted(r['ms'] for r in rows)[len(rows)//2])
    for r in rows:
        if r['result']!='right':print(' ',r['id'],r['result'],'|',r['said'],'| want',r['want'],'got',r['got'],'|',json.dumps(r['form']))
def check():
    """The finder alone, with forms filled in by hand."""
    S=[dict(n=i+1,kind='image' if i<4 else 'button',text=t,colour='green' if i==1 else 'blue',x=100+200*(i%4),y=100+300*(i//4),w=150,h=100) for i,t in enumerate('Whale Boat Harbour Whales Send Cancel'.split())]
    c=dict(screen=S,before=[dict(did='click',n=2)])
    for f,want in((dict(kind='image',count=3,count_from='right'),2),(dict(kind='button',not_the_last_click=True),'ask'),(dict(relation='after',to='last_click'),3),(dict(relation='below',to='thing',to_named='boat'),6),(dict(across='right',down='top'),4),(dict(kind='button',across='left'),5),(dict(unsure=True,kind='button',count=1),'ask'),(dict(go_back_to='click_before_last'),'ask'),(dict(named='harbour'),3),(dict(named='volcano'),'ask'),({},'ask')):
        got=find(f,c);assert got==want,(f,want,got)
    for x,want in(([['kind','image'],['count',3,'right']],2),([['where','below','the boat picture']],6),([['where','after','it']],3),([['not','the green one'],['down','top'],['count',1,'left']],1),([['other'],['kind','button']],'ask'),([['unsure']],'ask')):
        got=find(form(x),c);assert got==want,(x,want,got)
    for _,x in SHOW2:form(json.loads(x))
    print('finder ok')
if __name__=='__main__':check() if sys.argv[1:]==['check'] else main(*sys.argv[1:])
