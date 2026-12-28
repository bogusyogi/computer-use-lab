"""Which thing on the screen is meant?   python3 -B point.py JSONL OUT ARM [PORT]        Format: POINT-SPEC.md

code  = every clue in the words narrows the list, and only one survivor counts. No clue understood, none left or several left: ask
model = a local model sees the same list as text, and may answer "ask"
both  = code first, the model only where the code found no clue at all. Where the code found several, it stays a question
"""
import json,re,sys,time
from collections import Counter
from pathlib import Path
from plan import NUM
COLOURS='red orange yellow green blue purple pink brown black white grey'.split();SAY={'gray':'grey','violet':'purple','navy':'blue','golden':'yellow','gold':'yellow','crimson':'red','teal':'green'}
KIND={'link':'link|links|result|results|hit','button':'button|buttons','image':'image|picture|photo|pic|images|pictures|photos|thumbnail','video':'video|videos|clip|film','email':'email|emails|mail|message|e-mail','tab':'tab|tabs','file':'file|files|document|doc|folder'}
STOP=set('the a an one ones that this it its to of on in at for from with about and or no not yes yeah please could can you i me my mean meant want click open press tap select choose pick go show actually sorry wait oh um uh er okay ok so just do now then there here thing item which is was says saying said called named where bit see look get give try let lets have take use instead again think would like hit put us we they them their out up down over by into some any all really well right-hand left-hand hand side towards near next previous other another first last mate love cheers thanks hang hold second sec'.split())
def stem(w):
    w=re.sub(r"'s$|'$",'',w)
    for e in('ations','ation','ings','ing','ese','ish','ian','ean','ies','ied','ers','er','ed','es','al','ch','s','n','y','e'):
        if w.endswith(e) and len(w)-len(e)>=4:return w[:-len(e)]
    return w
LANDS=[set(x.split()) for x in('france french','germany german','spain spanish','italy italian','greece greek','britain british uk','england english','scotland scottish','ireland irish','wales welsh','netherlands dutch holland','denmark danish','sweden swedish','norway norwegian','finland finnish','poland polish','turkey turkish','portugal portuguese','switzerland swiss','china chinese','japan japanese','thailand thai','america american usa us','iceland icelandic')]
words=lambda t:re.findall(r"[a-z0-9][a-z0-9'-]*",t.lower())
def about(name,t):
    if any(name in g and g&set(words(t)) for g in LANDS):return True
    a,b=stem(name),[stem(x) for x in words(t)];return any(len(a)>=6 and len(x)>=6 and a[:6]==x[:6] or a==x or len(a)>=4 and len(x)>=4 and (a.startswith(x) or x.startswith(a)) for x in b)
cx=lambda o:o['x']+o['w']/2
cy=lambda o:o['y']+o['h']/2
def number(t):
    m=re.search(r'\b(?:second|third|2nd|3rd)[ -](?:to|from)(?: the)?[ -](?:last|end|bottom)\b|\b(?:last|next)[ -]but[ -]one\b|\bpenultimate\b',t)
    if m:return -3 if m[0].startswith(('third','3rd')) else -2
    m=re.search(r'\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|final|\d+(?:st|nd|rd|th))\b|\b(?:number|no\.?|item|option|result) (one|two|three|four|five|six|seven|eight|nine|\d+)\b',t)
    if not m:return None
    w=m[1] or m[2];return -1 if w=='final' else NUM.get(w) or int(re.match(r'\d+',w)[0])
def code(c):
    """Returns the answer and how it was reached: one, several, none, or no clue."""
    L=c['screen'];t=c['said'].lower().replace('’',"'");clicks=[b['n'] for b in c['before'] if b['did']=='click'];last=clicks[-1] if clicks else None;by={o['n']:o for o in L}
    # What is said after a correction is what counts, unless nothing is left there.
    p=re.split(r"\b(?:no wait|scratch that|i mean|i meant|sorry|actually|rather)\b,?",t);t2=p[-1].strip(' ,.') if len(p)>1 and len(words(p[-1]))>=2 else t
    not_that=bool(re.search(r"\b(?:not|no)\b.{0,12}\b(?:that|this|it|the)\b|^no\b|\bwrong\b|\bother\b|\belse\b|\binstead\b",t));t=t2;clue=False;C=list(L)
    kinds_in=lambda x:[k for k,v in KIND.items() if re.search(rf'\b(?:{v})\b',x) and any(o['kind']==k for o in L)]
    colours_in=lambda x:[SAY.get(w,w) for w in words(x) if SAY.get(w,w) in COLOURS]
    # The person says they are not sure themselves.
    if re.search(r"\b(?:can't|cannot|don't|can not|do not) (?:quite )?(?:remember|recall|know|tell)\b|\bnot sure\b|\bno idea\b",t):return 'ask','several'
    # What was clicked before, as opposed to where it stands.
    if clicks:
        OPENED=r'(?: that)? i(?: just|\'d| had| have|\'ve)? (?:click|open|tri|pick|chose|press|look|visit|select|did|had)'
        earlier=[n for n in clicks if n!=last]
        if re.search(r'\bfirst(?: \w+)?'+OPENED,t):return clicks[0],'one'
        if earlier and re.search(r'\b(?:back|return)\b.*\b(?:previous|one before)\b|\b(?:previous|one before)(?: \w+)?'+OPENED+r'|'+OPENED+r'\w* before\b',t):return earlier[-1],'one'
        if len(clicks)>1 and clicks[0]!=1 and re.search(r'\b(?:back|return)\b.*\bfirst\b',t):return 'ask','several'
        if re.search(r'\bnot the (?:next|following)\b.*\b(?:after|next)\b',t):return (last+2,'one') if last+2<=len(L) else ('ask','none')
    # "Not the green one, the other button": what is ruled out goes, and only the rest is read.
    x=re.match(r'^(?:no,? |um,? |er,? )*not the ([^,.;]+?)(?:[,.;]| but\b)\s*(.+)$',t)
    if x:
        k,co=kinds_in(x[1]),colours_in(x[1]);nm=[w for w in words(x[1]) if w not in STOP and w not in COLOURS and SAY.get(w,w) not in COLOURS and not any(re.fullmatch(v,w) for v in KIND.values())]
        if k or co or nm:C=[o for o in C if not((not k or o['kind'] in k) and (not co or o['colour'] in co) and (not nm or any(about(q,o['text']) for q in nm)))];t=x[2]
    # In "the button under the green picture", what follows "under" describes the picture.
    rel_at=re.search(r'\b(?:above|over|below|beneath|under|underneath|next to|beside|left of|right of|after|before|between)\b',t);head=t[:rel_at.start()] if rel_at else t
    kinds=kinds_in(head)
    if not kinds and last and re.search(r'\bother\b',t) and any(o['kind']==by[last]['kind'] and o['n']!=last for o in C):C=[o for o in C if o['kind']==by[last]['kind']]
    if kinds:
        C=[o for o in C if o['kind'] in kinds]
    col=colours_in(head)
    if col:clue=True;C=[o for o in C if o['colour'] in col]
    # Named things: words that are neither grammar nor a clue of another sort.
    anchor=None;m=re.search(r'\b(above|over|below|beneath|under|underneath|next to|beside|left of|right of|after|before|between)\b (?:the |that |this )?(.+)$',t)
    def names(x):return [w for w in words(x) if w not in STOP and w not in COLOURS and SAY.get(w,w) not in COLOURS and w not in NUM and not re.search(r'^\d',w) and not any(re.fullmatch(v,w) for v in KIND.values()) and w not in('left','right','top','bottom','middle','centre','center','corner','tall','skinny','narrow','thin','slim','headline','heading','title','big','bigger','biggest','large','larger','largest','small','smaller','smallest','tiny','huge','little','wide','widest','tall','tallest','above','below','under','underneath','beneath','between','beside','after','before','upper','lower','end','start','back','list','page','screen','row','column','line','penultimate','final','number','option','item','result')]
    def best(x,P):
        w=names(x)
        if not w:return None
        s=[(sum(about(q,o['text']) for q in w),o) for o in P];top=max((a for a,_ in s),default=0);return [o for a,o in s if a==top] if top else []
    if m:
        rel,rest=m[1],m[2];A=best(rest,L)
        if rel=='between':
            two=[best(q,L) for q in re.split(r'\band\b',rest)]
            if len(two)==2 and all(q and len(q)==1 for q in two):
                a,b=two[0][0]['n'],two[1][0]['n'];clue=True;C=[o for o in C if min(a,b)<o['n']<max(a,b)];A=None;m=None
        if m and A is None and (kinds_in(rest) or colours_in(rest)):k,co=kinds_in(rest),colours_in(rest);A=[o for o in L if (not k or o['kind'] in k) and (not co or o['colour'] in co)]
        if m and not A and re.search(r'\b(?:headline|heading|title)\b',rest):A=L[:1]
        if m and not A and (re.search(r'\b(?:that|this|it)\b',t[m.start():]) or not names(rest)) and last:A=[by[last]]
        if m and A and len(A)==1:
            anchor=A[0];clue=True;o0=anchor;same_col=lambda o:abs(cx(o)-cx(o0))<max(o['w'],o0['w'])*.6+20;same_row=lambda o:abs(cy(o)-cy(o0))<max(o['h'],o0['h'])*.6+8
            if rel in('above','over'):K=[o for o in C if cy(o)<o0['y'] and same_col(o)];C=sorted(K,key=lambda o:-cy(o))[:1]
            elif rel in('below','beneath','under','underneath'):K=[o for o in C if cy(o)>o0['y']+o0['h'] and same_col(o)];C=sorted(K,key=cy)[:1]
            elif rel=='left of':C=sorted([o for o in C if cx(o)<cx(o0) and same_row(o)],key=lambda o:-cx(o))[:1]
            elif rel=='right of':C=sorted([o for o in C if cx(o)>cx(o0) and same_row(o)],key=cx)[:1]
            elif rel in('next to','beside'):C=[o for o in C if o is not o0 and same_row(o)];C=[o for o in C if abs(o['n']-o0['n'])==1] or C
            elif rel=='after':C=[o for o in C if o['n']>o0['n']][:1]
            elif rel=='before':C=[o for o in C if o['n']<o0['n']][-1:]
        elif m and A:return 'ask','several'
        elif m and A==[]:return 'ask','none'
    if not anchor and last and (q:=re.search(r'\b(?:the )?(?:one|thing|link|result|button|picture|email|video|tab|file)?\s*(?:just |right |directly )?(above|below|underneath|beneath|under)\b(?: (?:it|that|this))?[ ,.!?]*$',t)):
        clue=True;o0=by[last];up=q[1]=='above';K=[o for o in C if (cy(o)<cy(o0) if up else cy(o)>cy(o0)) and o is not o0 and abs(cx(o)-cx(o0))<max(o['w'],o0['w'])*.6+20];C=sorted(K,key=lambda o:abs(cy(o)-cy(o0)))[:1];anchor=o0
    if not anchor:
        N=best(t,C)
        if N:clue=True;C=N
        elif N==[] and names(t) and not clue:named_nothing=True
        else:named_nothing=False
        # Next and previous count from the last click, within what is left of the list.
        if last and re.search(r'\b(?:next|following|one after|after that|one down)\b',t) and not re.search(r'\bnext to\b|\bnext but\b',t):
            clue=True;C=[o for o in C if o['n']>last][:1]
        elif last and re.search(r'\b(?:previous|one before|before that|prior|one up)\b',t):
            clue=True;C=[o for o in C if o['n']<last][-1:]
        elif re.search(r'\b(?:other|another|different)\b',t):
            clue=True;C=[o for o in C if o['n']!=last] if last else C
            seen=[o for o in C if o['n'] in clicks]
            if len(C)>1 and len(clicks)>1 and len(C)-len(seen)==1:C=[o for o in C if o not in seen]
    # Size, then place, then number, each within what is left.
    if len(C)>1:
        area=lambda o:o['w']*o['h'];z=1 if re.search(r'\b(?:big|bigger|biggest|large|larger|largest|huge|giant|main)\b',t) else -1 if re.search(r'\b(?:small|smaller|smallest|tiny|little|tiniest)\b',t) else 0
        if z:
            clue=True;S=sorted(C,key=lambda o:-z*area(o));C=[o for o in S if max(area(o),area(S[0]))<1.25*min(area(o),area(S[0]))];C.sort(key=lambda o:o['n'])
        y=1 if re.search(r'\b(?:tall|tallest|skinny|narrow|thin|slim)\b',t) else -1 if re.search(r'\b(?:wide|widest)\b',t) else 0
        if y and len(C)>1:
            clue=True;f=lambda o:(o['h']/o['w'])**y;S=sorted(C,key=lambda o:-f(o));C=sorted([o for o in S if f(o)*1.25>f(S[0])],key=lambda o:o['n'])
    n=number(t);fr=re.search(r'\bfrom (?:the )?(right|left|bottom|top|end)\b',t)
    if n is not None and fr and not anchor:
        # Counted from one side. The side is not a place then.
        if fr[1] in('right','left'):C=sorted(C,key=cx)
        n=-abs(n) if fr[1] in('right','bottom','end') else n;t=t[:fr.start()]+t[fr.end():]
    if not anchor and len(C)>1:
        X,Y=[cx(o) for o in C],[cy(o) for o in C];tol=lambda v:.12*(max(v)-min(v))+6
        def side(f,v,far):return [o for o in C if abs(f(o)-(max(v) if far else min(v)))<=tol(v)]
        P=C
        for w,f,v,far in((r'\b(?:left|leftmost|left-hand)\b',cx,X,0),(r'\b(?:right|rightmost|right-hand)\b(?! (?:now|away|then|so))',cx,X,1),(r'\b(?:top|topmost|upper|highest)\b',cy,Y,0),(r'\b(?:bottom|bottommost|lower|lowest)\b',cy,Y,1)):
            if re.search(w,t) and not re.match(r"^(?:right|all right)[, ]",t) and max(v)-min(v)>12:clue=True;K=side(f,v,far);P=[o for o in P if o in K]
        if re.search(r'\b(?:middle|centre|center)\b',t):
            clue=True;s=sorted(P,key=(cx if max(X)-min(X)>max(Y)-min(Y) else cy))
            if len(P)==9:s=sorted(P,key=lambda o:(o['y'],o['x']))
            P=[s[len(s)//2]] if len(s)%2 else s[len(s)//2-1:len(s)//2+1]
        if n is None or len(P)>=abs(n) and P is not C:C=P
    if n is not None and not anchor:
        clue=True;C=[C[n-1 if n>0 else n]] if 0<abs(n)<=len(C) else []
    if not clue and kinds and len(C)==1:clue=True
    # The thing just rejected is never the answer.
    if not_that and last and len(C)>1:C=[o for o in C if o['n']!=last]
    if not clue:return 'ask','no clue'
    return (C[0]['n'],'one') if len(C)==1 else ('ask','several' if C else 'none')
def ask(port,c):
    from urllib.request import Request,urlopen
    L='\n'.join(f"{o['n']}: {o['colour']} {o['kind']} \"{o['text']}\", left {o['x']}, top {o['y']}, {o['w']} wide, {o['h']} high" for o in c['screen']);b='; '.join(x['did']+(f" {x['n']}" if 'n' in x else '') for x in c['before']) or 'nothing'
    m=[dict(role='system',content='A person points at one thing on a 1200 by 800 page with words. Answer with its number. Answer "ask" when several fit equally well or nothing fits. If they reject what was just clicked, it is not that one.'),dict(role='user',content=f"On the screen:\n{L}\nJust done: {b}\nThe person says: {c['said']}")]
    s=dict(type='object',properties=dict(answer=dict(enum=[*[str(o['n']) for o in c['screen']],'ask'])),required=['answer'],additionalProperties=False)
    r=json.loads(urlopen(Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(dict(temperature=0,max_tokens=20,messages=m,response_format=dict(type='json_schema',json_schema=dict(name='a',schema=s)))).encode(),{'Content-Type':'application/json'}),timeout=300).read())
    a=json.loads(r['choices'][0]['message']['content'])['answer'];return a if a=='ask' else int(a)
def main(f,out,arm,port='8080'):
    rows=[]
    for l in Path(f).read_text().splitlines():
        if not l.strip():continue
        c=json.loads(l);t=time.monotonic();got,how=code(c)
        if arm=='model' or arm=='both' and how=='no clue':got,how=ask(port,c),'model'
        r='right' if got==c['want'] else 'asked_needlessly' if got=='ask' else 'guessed' if c['want']=='ask' else 'wrong_thing';rows.append(dict(id=c['id'],said=c['said'],want=c['want'],got=got,how=how,result=r,ms=round(1000*(time.monotonic()-t),2)))
    Path(out).write_text(json.dumps(dict(arm=arm,rows=rows)))
    for k,x in(('clear',[r for r in rows if r['want']!='ask']),('unclear',[r for r in rows if r['want']=='ask'])):print(arm,k,len(x),dict(Counter(r['result'] for r in x)))
    m=sorted(r['ms'] for r in rows);print(arm,'median ms',m[len(m)//2])
    for r in rows:
        if r['result']!='right':print(' ',r['id'],r['result'],r['how'],'|',r['said'],'| want',r['want'],'got',r['got'])
if __name__=='__main__':main(*sys.argv[1:])
