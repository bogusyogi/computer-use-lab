"""Spoken requests into steps, in three ways.   python3 -B plan.py TSV OUT ARM [PORT]      Format: SPEC.md

rules = fixed grammar only. What it does not know it hands to the agent, or ignores when it is ordinary talk
model = a small local model behind a llama server, held to the format by a JSON schema
both  = rules when every part is understood, the model for the rest. Ordinary talk by the rules stays ordinary talk
"""
import json,re,sys,time
from collections import Counter
from pathlib import Path
NUM=dict(first=1,second=2,third=3,fourth=4,fifth=5,sixth=6,seventh=7,eighth=8,ninth=9,tenth=10,last=-1,one=1,two=2,three=3,four=4,five=5,six=6,seven=7,eight=8,nine=9)
SITES={k:v for v,ks in {'wikipedia.org':'wikipedia','youtube.com':'youtube|you tube','mail.google.com':'gmail|google mail','maps.google.com':'google maps','github.com':'github|git hub','bbc.co.uk':'bbc|the bbc|bbc news','ebay.com':'ebay','amazon.com':'amazon','reddit.com':'reddit','google.com':'google','netflix.com':'netflix','x.com':'twitter|x','linkedin.com':'linkedin|linked in','facebook.com':'facebook','instagram.com':'instagram','stackoverflow.com':'stack overflow','docs.google.com':'google docs','drive.google.com':'google drive','calendar.google.com':'google calendar','news.ycombinator.com':'hacker news','duckduckgo.com':'duckduckgo|duck duck go','bing.com':'bing','imdb.com':'imdb','etsy.com':'etsy','twitch.tv':'twitch','pinterest.com':'pinterest','medium.com':'medium','nytimes.com':'the new york times|new york times','theguardian.com':'the guardian|guardian','cnn.com':'cnn','spotify.com':'spotify','yelp.com':'yelp','booking.com':'booking dot com','tripadvisor.com':'tripadvisor|trip advisor','archive.org':'the internet archive|internet archive','openstreetmap.org':'openstreetmap|open street map'}.items() for k in ks.split('|')}
POLITE=r"(?:please|just|uh|um|er|okay|ok|hey|so|right|now|well|alright|kindly|quickly|maybe|go ahead and|(?:can|could|would|will) you(?: please)?|(?:i want|i need|i'd like|i would like) (?:you )?to|let's|lets|i want you to|for me|thanks|thank you|if you can|real quick|again)"
FIX=r"(?:,|\b)\s*(?:no,? wait|wait,? no|no no|scratch that|sorry|i mean|i meant|actually|make that|or rather|rather|no)\b[, ]*"
VERB=r"(?:open|launch|start|fire up|bring up|pull up|load|go|head|take me|navigate|visit|jump|get me|show me|search|look up|look for|google|find|click|tap|press|select|choose|pick|play|back|forward|reload|refresh|close|shut|switch|scroll|page|type|write|enter|copy|paste|undo|screenshot|take|grab|make|create|new|turn|volume|mute|unmute|quieter|louder)"
def address(t):
    t=re.sub(r'\s+slash\s+','/',re.sub(r'\s+dot\s+','.',t.strip()));t=re.sub(r'(?<=/)(\w+)$',lambda m:str(NUM.get(m[1],m[1])),t)
    return re.sub(r'^(https?://)?(www\.)?','',t.replace(' ','')) if re.search(r'\w\.[a-z]{2,}(/|$)',t) else None
def site(t):
    t=re.sub(r"^(?:the|my)\s+(?=\S)|\s+(?:website|site|homepage|home page|page)$",'',t.strip());return address(t) or SITES.get(t) or SITES.get('the '+t)
def which(t):
    m=re.search(r'\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|\d+)(?:st|nd|rd|th)?\b',t);n=re.search(r'\b(?:number|tab|result|link) (one|two|three|four|five|six|seven|eight|nine|\d+)\b',t)
    m=n or m;return None if not m else NUM.get(m[1]) or int(m[1])
def step(p):
    """One part into steps, or None when it is not understood."""
    p=p.strip(' ,.?!');f=lambda x:re.fullmatch(x,p)
    if f(r'(?:go |move |take me )?back(?: a page| one page| to the (?:last|previous) page)?'):return [['back']]
    if f(r'(?:go |move )?forward(?: a page| one page)?'):return [['forward']]
    if f(r'(?:reload|refresh)(?: (?:the|this) page| this| it| that)?'):return [['reload']]
    if f(r'(?:open|make|create|give me|start)?\s*(?:a |another )?new tab|open (?:a|another) tab'):return [['new_tab']]
    if f(r'(?:close|shut)(?: (?:the|this|that|current|the current))? tab'):return [['close_tab']]
    if (m:=f(r'(?:switch|go|jump|move|change)(?: over)? to (.*\btab\b.*)|(?:open|select|show me) (?:the )?((?:first|second|third|fourth|fifth|last|\d\w*) tab)')) and which(m[1] or m[2]):return [['switch_tab',which(m[1] or m[2])]]
    if (m:=f(r'(?:scroll|page)(?: (?:the page|a bit|a little|further|back|it))* (up|down).*')):return [['scroll',m[1]]]
    if f(r'(?:copy)(?: (?:that|this|it|the (?:selected )?text|the selection))?'):return [['copy']]
    if f(r'(?:paste)(?: (?:that|this|it|here|it here|that here|in here|it in))*'):return [['paste']]
    if (m:=f(r'paste (?:that|this|it) (?:in|into) (.+)')) and len(m[1].split())<4:return [['open_app',re.sub('^(?:the|my) ','',m[1])],['paste']]
    if f(r'undo(?: (?:that|this|it|the last (?:thing|step|change)))?'):return [['undo']]
    if f(r'(?:take|grab|get|make)?\s*(?:a |another )?(?:screenshot|screen shot|screen grab)(?: of (?:this|that|the screen))?'):return [['screenshot']]
    if (m:=f(r'(?:make|create|start|add|open|write)?\s*(?:a |another |me a )?(?:new|blank) (?:note|document|doc|message|email|file|page|event|reminder|spreadsheet)')):return [['new_item']]
    if re.search(r'\b(volume|sound|quieter|louder|mute|music)\b',p) and not re.search(r'\bunmute|search|play\b',p):
        for a,b in(('mute','mute'),('down|lower|quieter|decrease|reduce','down'),('up|raise|louder|increase','up')):
            if re.search(rf'\b(?:{a})\b',p):return [['volume',b]]
    if (m:=f(r'(?:type|write|enter|type in|type out|write down)(?: in)?(?: the words?)? (.+)')):return [['type',m[1]]]
    if (m:=f(r'(?:search|google|look)(?: (?:for|up|it for))* (.+?)(?: on (?:the )?(?:web|internet|google))?')) and not f(r'look (?:at|like).*'):
        q=m[1]
        # "search Wikipedia for X" and "search for X on Wikipedia" name the place as well.
        if (n:=re.fullmatch(r'(.+?) for (.+)',q)) and site(n[1]):return [['go',site(n[1])],['search',n[2]]]
        if (n:=re.fullmatch(r'(.+) on (.+)',q)) and site(n[2]):return [['go',site(n[2])],['search',n[1]]]
        return [['search',re.sub('^for ','',q)]]
    if (m:=f(r'(?:click|tap|press|select|choose|pick|play|open|go to|show me)(?: on)?(?: the)? ((?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|\d+\w*|(?:result|link|number) \w+)(?: (?:one|result|link|video|hit|article|item|email|message|story|option|song|picture|image|headline|post|entry))?)(?: (?:there|on the (?:list|page)|in the list))?')) and which(m[1]):return [['click',which(m[1])]]
    if f(r'(?:open|launch|start|fire up|bring up|pull up|load|get|show)(?: up)?(?: me)? (?:the|a|my|your)?\s*(?:web ?)?(?:browser|internet)(?: up)?'):return [['open_browser']]
    if (m:=f(r'(?:go|head|jump|navigate|take me|get me|visit|browse|surf|bring me)(?: back)?(?: over| on| straight)*(?: to| onto)?(?: the website| the site)? (.+)')):
        s=site(m[1]);return [['go',s]] if s else None
    if (m:=f(r"(?:open|launch|start|fire up|bring up|pull up|load|run|show me|switch to|put on)(?: up)? (.+?)(?: up| app| application| program| for me)*")):
        n=re.sub(r'^(?:the|my|up) ','',m[1]);s=site(n)
        if s and n not in('spotify','google drive'):return [['go',s]]
        # An app's name is short and has no ordinary words that describe something on the screen.
        if len(n.split())<=3 and not re.search(r"\b(that|this|it|from|with|about|a|an|one|email|file|folder|window|door|page|link|thing|same|for|to|in|of|new|video|picture|document|message|photo)\b",n):return [['open_app',n]]
    return None
TALK=r"(?:i|i'm|i'll|i've|we|we're|we'll|we've|she|he|they|it|it's|that|that's|there|my|our|his|her|their|yesterday|tomorrow|when|if|because|people|someone|everyone|nobody|the|this|these|those|did|do you|does|have you|are you|is|was|were|maybe we|then she|then he|and then (?:she|he|i|we|they))\b"
def rules(said):
    t=re.sub(r"[“”\"]",'',said.lower().replace('’',"'")).strip(' .?!')
    if re.match(rf"(?:{POLITE}[, ]+)*(?:do not|don't|dont|never|stop yourself|hold off|not yet|leave)\b",t):return [['nothing']],'talk'
    t=re.sub(rf"^(?:{POLITE}[, ]+)+",'',t);t=re.sub(rf"(?:[, ]+{POLITE})+$",'',t).strip()
    if re.match(TALK,t):return [['nothing']],'talk'
    parts=re.split(FIX,t)
    if len(parts)>1:
        a,b=parts[-2].strip(' ,'),parts[-1].strip(' ,')
        if not b:return None,'unknown'
        if re.match(VERB+r'\b',b):t=b if not re.search(r'\b(?:and|then)\b',a) else a[:[m.start() for m in re.finditer(r'\b(?:and|then)\b',a)][-1]]+' then '+b
        elif (m:=re.match(r'(to|for|in|on|from)\b',b)) and (k:=[x.start() for x in re.finditer(rf'\b{m[1]}\b',a)]):t=a[:k[-1]]+b
        else:
            # A bare name replaces what the last verb was about.
            m=re.match(r'(.*\b(?:open|launch|start|go to|head to|visit|search for|look up|type|to|for)) .+',a);t=(m[1]+' '+b) if m else b
    out=[]
    for p in re.split(rf"\s*(?:,\s*)?\b(?:and then|after that|and after that|then|and also|and)\b,?\s+(?=(?:{POLITE}\s+)*{VERB}\b)|,\s*(?=(?:{POLITE}\s+)*{VERB}\b)",t):
        p=re.sub(rf"^(?:{POLITE}[, ]+)+|(?:[, ]+{POLITE})+$",'',(p or '').strip(' ,'));p=re.sub(rf"^(?:{POLITE}[, ]+)+",'',p)
        if not p:continue
        s=step(p)
        if s is None:return ([['agent']],'unknown')
        out+=s
    return (out,'known') if out else (None,'unknown')
VERBS=['open_app','open_browser','go','search','click','back','forward','reload','new_tab','close_tab','switch_tab','scroll','type','copy','paste','undo','screenshot','new_item','volume','agent','nothing']
# Each verb may only have the argument it needs. The first round let a model add one where none belongs, and counted that against it.
NEED=dict(open_app='string',go='string',search='string',type='string',click='integer',switch_tab='integer',scroll=['up','down'],volume=['up','down','mute'])
one=lambda v:dict(type='array',minItems=2,maxItems=2,prefixItems=[dict(const=v),dict(enum=NEED[v]) if isinstance(NEED[v],list) else dict(type=NEED[v])]) if v in NEED else dict(type='array',minItems=1,maxItems=1,prefixItems=[dict(const=v)])
SCHEMA=dict(type='array',minItems=1,maxItems=6,items=dict(anyOf=[one(v) for v in VERBS]))
SHOTS=[('open the browser and go to Wikipedia','[["open_browser"],["go","wikipedia.org"]]'),('could you search for cheap tents and open the second one','[["search","cheap tents"],["click",2]]'),('open Slack, no wait, open Teams','[["open_app","teams"]]'),('no, the other one','[["agent"]]'),("I'll open the window when I get home",'[["nothing"]]'),("don't close that yet",'[["nothing"]]'),('reply to the last email and say yes','[["agent"]]'),('make a new note and type buy milk','[["new_item"],["type","buy milk"]]')]
def ask(port,said,before):
    from urllib.request import Request,urlopen
    sys_=Path(__file__).with_name('SPEC.md').read_text().split('One line per request')[1].split('`steps` is')[1]
    m=[dict(role='system',content='Turn one spoken request into steps. Answer with the JSON list only. `steps` is'+sys_)]
    for a,b in SHOTS:m+=[dict(role='user',content=a),dict(role='assistant',content=b)]
    talk=''.join(f'(said before: {x})\n' for x in before[-2:]);m.append(dict(role='user',content=talk+said))
    r=json.loads(urlopen(Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(dict(temperature=0,max_tokens=160,messages=m,response_format=dict(type='json_schema',json_schema=dict(name='steps',schema=SCHEMA)))).encode(),{'Content-Type':'application/json'}),timeout=300).read())
    try:return json.loads(r['choices'][0]['message']['content'])
    except ValueError:return None
def tidy(x):
    x=re.sub(r'^(https?://)?(www\.)?','',str(x).lower()).strip(' /.');return re.sub(r'\b(the|a|an|my)\s+','',re.sub(r'[^\w./*+-]+',' ',x)).strip()
def same(a,b):return a is not None and [[s[0],*map(tidy,s[1:])] for s in a]==[[s[0],*map(tidy,s[1:])] for s in b]
def judge(got,want):
    if same(got,want):return 'right'
    acts=lambda s:s and s[0][0] not in('agent','nothing')
    if not acts(got):return 'left_to_the_agent' if got and got[0][0]=='agent' else 'ignored'
    return 'acted_on_ordinary_talk' if want[0][0]=='nothing' else 'wrong_action'
def main(tsv,out,arm,port='8080'):
    rows=[];before={}
    for l in Path(tsv).read_text().splitlines():
        if not l.strip() or l.startswith(('#','id\t')):continue
        i,talk,said,want=l.split('\t');want=json.loads(want);t=time.monotonic();got,kind=rules(said);used='rules'
        if arm=='model' or arm=='both' and kind=='unknown':got,used=ask(port,said,before.get(talk,[])),'model'
        got=got or [['agent']];before.setdefault(talk,[]).append(said)
        rows.append(dict(id=i,talk=talk,said=said,want=want,got=got,used=used,result=judge(got,want),ms=round(1000*(time.monotonic()-t),2)))
    Path(out).write_text(json.dumps(dict(arm=arm,rows=rows)));k=lambda r:'talk' if r['want'][0][0]=='nothing' else 'agent' if r['want'][0][0]=='agent' else 'chain' if len(r['want'])>1 else 'single'
    for g in('single','chain','agent','talk'):print(arm,g,dict(Counter(r['result'] for r in rows if k(r)==g)))
    m=sorted(r['ms'] for r in rows);print(arm,'median ms',m[len(m)//2],'slowest',m[-1])
    for r in rows:
        if r['result']!='right':print(' ',r['id'],r['result'],'|',r['said'],'| want',json.dumps(r['want']),'| got',json.dumps(r['got']))
if __name__=='__main__':main(*sys.argv[1:])
