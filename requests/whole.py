"""Was the whole sentence used, and was every correction applied?   python3 -B whole.py ROWS.jsonl|TSV... [-v]    or    selftest

The rules in plan.py can be sure and wrong, and then nobody else is asked. This looks at their answer from outside: every word said must be
accounted for by a step, or be plain filler. If not, the answer is not acted on: the kind becomes 'unsure', for a second proposal or a question.
plan.py itself is not changed, because the sealed test (SEALED.md) is measured against it as it was.
"""
import json,re,sys
from collections import Counter
from pathlib import Path
from plan import FIX,SITES,judge,rules
W=lambda t:re.findall(r"[a-z0-9]+(?:['.][a-z0-9]+)*",t)
GLUE=set("please just uh um er okay ok hey so right now well alright kindly quickly maybe can could would will you i want need i'd like to let's lets me my thanks thank if real quick again and then after that also the a an of on in at for up go ahead with it's this over straight back".split())-{'back','if'}|{'once','more','touch','notch','bit'}
# The words each step may use up besides its argument.
VOC={k:set(v.split()) for k,v in dict(open_app='open launch start fire bring pull load run show switch put app application program get',open_browser='open launch start fire bring pull load get show web browser internet',
 go='go head jump navigate take get visit browse surf bring website site homepage home page open launch start pull load show switch run back',search='search google look web internet',
 click='click tap press select choose pick play open go show number one result link video hit article item email message story option song picture image headline post entry there page list first second third fourth fifth sixth seventh eighth ninth tenth last',
 back='go move take back page one last previous',forward='go move forward page one',reload='reload refresh page it',new_tab='open make create give start new another tab',close_tab='close shut current tab',
 switch_tab='switch go jump move change open select show tab number one first second third fourth fifth sixth seventh eighth ninth tenth last',scroll='scroll page bit little further it up down back',type='type write enter out down words word',
 copy='copy it text selected selection',paste='paste it here',undo='undo it last thing step change',screenshot='take grab get make another screenshot screen shot',new_item='make create start add open write another new blank note document doc message email file page event reminder spreadsheet',
 volume='turn volume sound music speaker mute quieter louder down lower decrease reduce up raise increase make it bit little').items()}
# One of these begins a step of its own, so there can be no more of them than steps.
HEAD=set('open launch search google click tap press select choose pick play reload refresh close shut switch scroll type write enter copy paste undo visit navigate mute'.split())
# Never part of an app's name in a request like these. Each was said for another reason: an order, a condition, a place on the page.
ODD=set("and then instead just actually wait sorry no not that this it from with about first second third fourth fifth last next tab page link result listing story video what's whatever please uh um".split())
def why(said,steps):
    """Nothing when every word is accounted for, else the reason."""
    t=re.sub(r"[“”\"]",'',said.lower().replace('’',"'")).strip(' .?!');flat=re.sub(r'\s+slash\s+','/',re.sub(r'\s+dot\s+','.',t));words=set(re.split(r'[\s,;:!?]+',flat))
    cut=[];left=t
    # "no, sorry, I mean" is one correction, not three.
    for m in re.finditer(FIX,t):
        if cut and not t[cut[-1][1]:m.start()].strip(' ,'):cut[-1]=(cut[-1][0],m.end())
        elif m.end()<len(t):cut.append((m.start(),m.end()))
    for s in steps:
        a=str(s[1]).lower() if len(s)>1 else ''
        if s[0]=='open_app' and set(W(a))&ODD or s[0]=='open_app' and re.search(r'[,:;]',a):return f'"{a}" is not a name'
        if s[0]=='go' and a not in SITES.values() and not any(re.sub(r'^(https?://)?(www\.)?','',w).strip('/.')==a.strip('/.') for w in words) and not re.search(r'/\d+$',a):return f'"{a}" was not said as one address'
        if s[0] in('search','type'):
            if re.match(r"(?:uh|um|er|this|that|me|into|in|the web|the internet|out|for)\b[ :,]",a+' ') and s[0]=='search' or s[0]=='type' and re.match(r"(?:this|that|in)\b *:|(?:out|up|back|uh|um|the following|it(?!'))\b",a):return f'"{a}" begins with something else'
            if re.search(r"\b(?:instead|in the (?:box|field|search bar)|into (?:it|the \w+)|first|rather)$|,? and$",a) and (s[0]=='type' or not a.endswith('first')):return f'"{a}" ends with something else'
            # A place named at the end, or an order that was never split off.
            if s[0]=='search' and re.search(r'\bon (?:the )?\w+$|, .*\b(?:scroll|click|open)\b',a):return f'"{a}" holds more than what to look for'
            if s[0]=='search' and any(re.search(rf'\b{re.escape(k)}\b',a.split(' for ')[0]) for k in SITES if len(k)>2) and ' for ' in a:return f'"{a}" names a place as well'
            if s[0]=='type' and a in t:
                # What was typed must run up to the next step or the end: "type I'm on the bus now" may not lose its "now".
                rest=t[t.rindex(a)+len(a):]
                if rest.strip(' ,.') and not re.match(r'\s*[,.;]?\s*(?:and|then|after|,)',rest):return f'"{rest.strip()}" was left out of the text'
        if a and s[0] not in('click','switch_tab','scroll','volume','go') and a in left:i=left.rindex(a);left=left[:i]+' '+left[i+len(a):]
    # An order not to do something is never part of a step. Inside dictated or searched words it is only text, and those are gone by now.
    if re.search(r"\b(?:don't|dont|do not|never)\b",left) or any(s[0]=='open_app' and re.search(r"\b(?:don't|dont|not|never)\b",str(s[1]).lower()) for s in steps):return 'something is not to be done'
    if cut:
        # Only what came before the last correction may go unused, and then none of it may be done as well.
        k=[s[0] for s in steps];last=re.sub(r'^(?:(?:just|please|then|and|the|a)\s+)+','',t[cut[-1][1]:]);first=re.match(r'\w+',last)
        if len(cut)>1:return 'corrected more than once'
        if any(n>1 for n in Counter(k).values()):return 'the same kind of step twice, after a correction'
        if set(W(last))&{'not','instead','first','before'}:return 'a correction about the order or about what not to do'
        said_after=set(W(last));args=[set(W(str(s[1]).lower())) for s in steps if len(s)>1 and isinstance(s[1],str) and s[0]!='go']
        if args and len(steps)>1 and not args[-1]&said_after and steps[-1][0] in('open_app','search','type'):return 'the last step does not come from the correction'
        left=last if not first or first[0] in HEAD else ''
        for s in steps:
            if len(s)>1 and str(s[1]).lower() in left:left=left.replace(str(s[1]).lower(),' ')
    L=[w for w in W(re.sub(r'\s+slash\s+','/',re.sub(r'\s+dot\s+','.',left)))];voc=set().union(*(VOC.get(s[0],set()) for s in steps))
    spoken={w for s in steps if s[0]=='go' for k,v in SITES.items() if v==s[1] for w in W(k)}|{w for s in steps if s[0]=='go' for w in W(str(s[1]))}
    odd=[w for w in L if w not in GLUE and w not in voc and w not in spoken and not re.fullmatch(r'\d+(?:st|nd|rd|th)?',w) and not(w in('one','two','three','four','five','six','seven','eight','nine') and voc&{'result','tab'}) and not re.search(r'\.[a-z]{2,}',w)]
    if odd:return 'not used: '+' '.join(odd)
    heads=sum(w in HEAD for w in L)
    if heads>len(steps):return f'{heads} commands said, {len(steps)} found'
    n=sum(len(re.findall(rf'\b{w}\b',' '.join(L))) for w in('scroll','click'));m=sum(s[0] in('scroll','click') for s in steps)
    if n>m:return 'a click or a scroll is missing'
    return ''
def checked(said):
    s,k=rules(said)
    if k!='known':return s,k,''
    r=why(said,s);return (s,'unsure',r) if r else (s,k,'')
def rows(f):
    for l in Path(f).read_text().splitlines():
        if f.endswith('.jsonl'):r=json.loads(l);yield r['id'],r['input'][-1]['content'].split('\n')[-1],json.loads(r['output'])
        elif l.strip():p=l.split('\t');yield p[0],p[2],json.loads(p[3])
def main(files,v):
    for f in files:
        n=Counter();show=[]
        for i,said,want in rows(f):
            s,k,r=checked(said)
            if k not in('known','unsure'):continue
            ok='right' if judge(s,want)=='right' else 'WRONG';n[ok,k]+=1
            if (ok=='right')==(k=='unsure'):show.append((ok,k,i,said,json.dumps(s),r))
        print(f"{f}: sure and wrong {n['WRONG','known']+n['WRONG','unsure']} -> {n['WRONG','known']}; right answers kept {n['right','known']} of {n['right','known']+n['right','unsure']}")
        if v:
            for x in show:print('  ',*x,sep=' | ')
def selftest():
    for said in('Type eggs and milk, no wait, type oat milk and eggs.','Scroll down click the third link.',"close the, no, don't close anything, and then turn the sound down",'open Books and turn the volume down and click the first one instead of the second'):assert checked(said)[1]!='known',said
    for said in("Type don't be late.",'open the browser and go to Wikipedia','open Slack, no wait, open Teams','Switch to tab two.','could you search for cheap tents and open the second one'):assert checked(said)[1]=='known',(said,checked(said))
    print('selftest ok')
if __name__=='__main__':selftest() if sys.argv[1:]==['selftest'] else main([a for a in sys.argv[1:] if a!='-v'],'-v' in sys.argv)
