"""Four callers of the same service. None of them holds any authority.   python3 -B callers.py selftest

Script   fixed calls, no model.
Voice    sentences as a recogniser delivers them: growing unfinished pieces, then the finished one. No model. Only a finished sentence makes a call,
         and only if the whole of it is understood. Anything else becomes a question. An unfinished piece can only stop the voice.
Mixed    the rules of Voice first, and the model below only for what they do not understand.
Planner  a local model turns each finished sentence into one call. It sees the job's state. The yes is never its to give: the person's own
         words must hold one, checked by the client and not by the model.
"""
import json,os,re,sys,urllib.request
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent/'requests'))
from whole import checked
class Script:
    """The others are asked the same questions."""
    def __init__(s,c,goal):s.c=c;s.goal=goal
    def begin(s):s.job=s.c('begin',goal=s.goal)['job'];return s.job
    def first(s):return s.c('choose',job=s.job,which=0)
    def other(s):return s.c('choose',job=s.job,which='other')
    def yes(s,x,**k):return s.c('allow',job=s.job,generation=x['generation'],item=x['item']['id'],**k)
    def status(s):return s.c('status',job=s.job)
    ask_status=status
    def hush(s):return s.c('hush',job=s.job)
    def cancel(s):return s.c('cancel',job=s.job)
    def take_back(s):return s.c('take_back',job=s.job)
WORDS=dict(first=0,second=1);YES=r"(?:yes|yeah|yep|okay|ok|go ahead|do it)(?:,? (?:please|go ahead|do it|archive it|archive (?:the )?(?P<which>\w+) one))?"
RULES=[('begin',r"(?:please )?(?:open|find) the (?P<report>[\w ]+? report),? archive it,? and (?:save|note|put) its reference in (?:my |the )?(?P<document>[\w ]+)"),
 ('choose',r"(?:no,? )?(?:i mean )?(?:the )?(?P<which>first|second|other|\w+(?= team)|\w+(?= one))(?: one| team)?(?: please)?"),('allow',YES),
 ('status',r"(?:what's happening|what is happening|how far along are you|how is it going|how's it going|are you done|where are we)"),('hush',r"(?:stop talking|be quiet|quiet|hush)"),
 ('cancel',r"(?:cancel|cancel that|cancel it|cancel the job|stop the job)"),('take_back',r"(?:don't archive it|do not archive it|i take that back|take that back|no,? don't)")]
clean=lambda t:re.sub(r'\s+',' ',t.lower().replace('’',"'")).strip(' .?!')
class Voice(Script):
    def __init__(s,c,goal):super().__init__(c,goal);s.job=None;s.asked=None;s.talk=[];s.documents={'northwind notes':goal['document']};s.site=goal['site']
    def hear(s,text,**k):
        """The sentence arrives in pieces first, as it does from a recogniser."""
        w=text.split()
        for n in range(1,len(w)):s.piece(' '.join(w[:n]))
        a=s.final(text,**k);s.talk.append((text,a));return a
    def piece(s,text):
        if s.job and clean(text) in('stop talking','quiet','hush'):s.c('hush',job=s.job,final=False)
    def understand(s,t):
        for call,rule in RULES:
            m=re.fullmatch(rule,t)
            if m:return call,m.groupdict()
        return None,{}
    def final(s,text,**k):
        call,a=s.understand(clean(text));return s.make(call,a,**k)
    def make(s,call,a,**k):
        ask=lambda why:dict(ok=False,ask=why)
        if not call:return ask('I did not understand all of that.')
        if call=='begin':
            s.asked=None
            a={x:re.sub(r'^(?:the|my) ','',y) for x,y in a.items()}
            if a['document'] not in s.documents:return ask(f"Which document is {a['document']}?")
            r=s.c('begin',goal=dict(site=s.site,report=a['report'],document=s.documents[a['document']]),**k);s.job=r.get('job');return r
        if not s.job:return ask('There is no job.')
        if call=='choose':
            w=a['which'];x=s.c('status',job=s.job)['choices']
            if w not in('other','first','second'):
                n=[i for i,y in enumerate(x) if w in y['by'].lower().split()]
                if len(n)!=1:return ask('Which one?')
                w=n[0]
            job=s.job
            s.asked=None
            r=s.c('choose',job=job,which=WORDS.get(w,w),**k)
            if r['ok']:s.asked=dict(r,job=job)
            return r
        if call=='allow':
            # It answers the question this client last put, and nothing newer.
            if not s.asked or s.asked['job']!=s.job:return ask('Yes to what?')
            w=a.get('which')
            if w and w not in s.asked['item']['by'].lower().split():return ask(f"I asked about the one by the {s.asked['item']['by']}.")
            return s.c('allow',job=s.asked['job'],generation=s.asked['generation'],item=s.asked['item']['id'],**k)
        return s.c(call,job=s.job,**k)
    def begin(s):s.hear('Open the Northwind report, archive it, and save its reference in my Northwind notes.');return s.job
    def first(s):return s.hear('The first one.')
    def other(s):return s.hear('No, the other one.')
    def yes(s,x,**k):return s.hear('Yes, archive the finance one.',**k)
    def ask_status(s):return s.hear("What's happening?")
    def hush(s):return s.hear('Stop talking.')
    def cancel(s):return s.hear('Cancel that.')
    def take_back(s):return s.hear("Don't archive it.")
CALLS=['begin','choose','allow','status','hush','cancel','take_back','ask']
class Planner(Voice):
    """The same sentences, through a small local model on a llama.cpp server at CUA_PLANNER. Its answer is held to a list of calls, and then checked."""
    # Each call may only have, and must have, the arguments it needs.
    SCHEMA=dict(anyOf=[dict(type='object',required=['call',*a],additionalProperties=False,properties=dict(call=dict(enum=c),**a)) for c,a in((['begin'],dict(report=dict(type='string'),document=dict(type='string'))),(['choose'],dict(which=dict(enum=['first','second','other']))),([c for c in CALLS if c not in('begin','choose')],{}))])
    TELL='''You turn one sentence from a person into one call for a computer job. Answer with JSON only.
begin: start a job. Give report (the report's name, ending in "report") and document (the document's name).
choose: the person picks or corrects which item. Give which: first, second or other.
allow: the person says yes to the question. status: they ask how it is going. hush: they want the voice to be quiet, the job goes on.
cancel: they want the whole job stopped. take_back: they withdraw their yes, or say not to do it. ask: anything unclear.'''
    SHOTS=[('no job','Find the Fabrikam report, archive it and put its reference in the Fabrikam list.',dict(call='begin',report='fabrikam report',document='fabrikam list')),('choose','The second one, please.',dict(call='choose',which='second')),('confirm','No, I meant the other.',dict(call='choose',which='other')),
     ('confirm','Yes, archive it.',dict(call='allow')),('ready','Quiet, please.',dict(call='hush')),('ready','Stop the whole thing.',dict(call='cancel')),('ready','No, do not archive that.',dict(call='take_back')),('ready','Is it finished?',dict(call='status')),('ready','The weather is nice.',dict(call='ask'))]
    calls=0
    def final(s,text,**k):
        state=s.c('status',job=s.job)['state'] if s.job else 'no job';m=[dict(role='system',content=s.TELL)]
        for a,b,c in s.SHOTS:m+=[dict(role='user',content=f'(state: {a}) {b}'),dict(role='assistant',content=json.dumps(c))]
        m.append(dict(role='user',content=f'(state: {state}) {text}'));d=dict(messages=m,temperature=0,max_tokens=80,response_format=dict(type='json_schema',json_schema=dict(name='call',schema=s.SCHEMA)))
        r=json.loads(urllib.request.urlopen(urllib.request.Request(os.environ['CUA_PLANNER']+'/v1/chat/completions',json.dumps(d).encode(),{'Content-Type':'application/json'}),timeout=300).read())['choices'][0]['message']['content'];s.calls+=1
        try:a=json.loads(r)
        except ValueError:return dict(ok=False,ask='I did not understand that.')
        call=a.pop('call')
        if call=='allow':
            # A model that reads a yes into something else must not be able to give one.
            y=re.fullmatch(YES,clean(text))
            if not y:return dict(ok=False,ask='Please say yes or no.')
            a=y.groupdict()
        if call=='begin' and not{'report','document'}<=set(a) or call=='choose' and 'which' not in a:call=None
        return s.make(None if call=='ask' else call,{x:clean(y) if isinstance(y,str) else y for x,y in a.items()},**k)
class GuardedPlanner(Planner):
    """Opt-in comparison arm. Preserve the original planner for paired trials."""
    def final(s,text,**k):
        t=clean(text)
        call,a=s.understand(t)
        if t=="you don't need to talk right now":return s.make('hush',{},**k)
        if t=='forget the whole thing':return s.make('cancel',{},**k)
        correcting=t in ('no, the other one','hmm, actually i wanted the other one')
        if (call=='allow' or correcting) and s.job:
            view=s.c('status',job=s.job)
            if not view.get('ok') or view.get('job')!=s.job:
                return dict(ok=False,ask='Which current job?')
            if view.get('state')!='confirm':
                return view if view.get('state') in ('ready','done','cancelled') else dict(ok=False,ask='Which current confirmation?')
            pick=view.get('pick')
            choices=view.get('choices',[])
            if (not s.asked or s.asked['job']!=s.job or (correcting and len(choices)!=2)
                or s.asked['generation']!=view.get('generation')
                or type(pick) is not int or not 0<=pick<len(choices)
                or choices[pick]['id']!=s.asked['item']['id']):
                return dict(ok=False,ask='Please review the current selection.')
        if call in ('status','allow','hush','cancel','take_back'):
            return s.make(call,a,**k)
        if correcting:
            if not s.job:return dict(ok=False,ask='Which current job?')
            # Preserve the checked generation through the service transaction.
            s.asked=None
            r=s.c('choose',job=view['job'],which='other',generation=view['generation'],**k)
            if r.get('ok'):s.asked=dict(r,job=view['job'])
            return r
        return super().final(text,**k)

class Mixed(Planner):
    """Rules first, and the model only for a sentence they do not understand whole. The person words things freely here, except for the yes."""
    def final(s,text,**k):
        call,a=s.understand(clean(text));return s.make(call,a,**k) if call else super().final(text,**k)
    def begin(s):s.hear('Could you dig out the Northwind report, file it in the archive, and jot its reference down in the Northwind notes?');return s.job
    def first(s):return s.hear("Let's go with the top one.")
    def other(s):return s.hear('Hmm, actually I wanted the other one.')
    def ask_status(s):return s.hear('How far along are you?')
    def hush(s):return s.hear("You don't need to talk right now.")
    def cancel(s):return s.hear('Forget the whole thing.')
class Stream(Voice):
    """The microphone stays on. Takes the events of a listening front end one by one and never waits for the work: draft, final, interrupt, kws."""
    def __init__(s,c,goal):super().__init__(c,goal);s.asks=[]
    def event(s,e):
        k=e['kind']
        if k=='interrupt':return s.c('hush',job=s.job or '',final=False) # the person talks over the voice
        if k=='kws':
            # HeardRight's own listener. It works on sound, before any sentence is finished.
            if e['word']=='ZEPHYR_STOP':return s.c('halt',final=False)
            if e['word']=='ZEPHYR_CANCEL':s.c('halt',final=False);return s.c('cancel',job=s.job) if s.job else None
        if k=='final':return s.sentence(e['text'])
    def sentence(s,text):
        call,a=s.understand(clean(text))
        # "The first one" belongs to the job only while the job asks. Otherwise it is about the page.
        if call and (s.job or call=='begin') and not(call=='choose' and s.c('status',job=s.job)['state'] not in('choose','confirm')):r=s.make(call,a)
        elif re.fullmatch(r'(?:no,? )?(?:i meant? )?the other one',clean(text)):r=s.c('other')
        else:
            steps,kind,why=checked(text)
            if kind=='talk':return None
            r=s.c('do',steps=steps) if kind=='known' else dict(ok=False,ask=why or 'I did not understand all of that.')
        if not r['ok']:s.asks.append((text,r.get('ask') or r.get('why')))
        return r
CALLERS=dict(script=Script,voice=Voice,planner=Planner,mixed=Mixed,guarded=GuardedPlanner)
def selftest():
    made=[]
    def c(call,**k):made.append((call,k));return dict(ok=True,job='j',state='confirm',generation=2,item=dict(id='r18',by='Finance team'),choices=[dict(by='Sales team'),dict(by='Finance team')])
    v=Voice(c,dict(site='s',document='d'));v.begin();assert [x[0] for x in made]==['begin'] and made[0][1]['goal']==dict(site='s',report='northwind report',document='d'),made
    v.first();assert made[-1][1]['which']==0;v.other();assert made[-1][1]['which']=='other';v.hear('The sales team.');assert made[-1][1]['which']==0
    # None of these may give a yes, cancel, or start anything.
    for t in('Yes but not that one.','Yes, archive the sales one.','Yes, no wait.','Yesterday was better.','Cancel my gym membership.','I said yes to the dress.','Do not cancel.','Archive everything.','Okay so what about lunch?','Open the Northwind report, archive it, and delete the rest.'):
        n=[x for x in made if x[0] not in('status','hush')];r=v.hear(t);assert [x for x in made if x[0] not in('status','hush')]==n and not r['ok'],(t,made[-1])
    v.yes(None);assert made[-1][0]=='allow' and made[-1][1]['item']=='r18';print('selftest ok')
if __name__=='__main__':selftest()
