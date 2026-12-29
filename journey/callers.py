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
from question import stamp,valid,matches
from copy import deepcopy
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
def uncertain(text,call):
    return call in ('choose','allow','cancel','take_back','begin') and any(mark in text for mark in '?？؟')

def clarify():
    return dict(ok=False,ask='Do you want to change the current job?')

class Voice(Script):
    def __init__(s,c,goal):super().__init__(c,goal);s.job=None;s.asked=None;s.carried=None;s.talk=[];s.documents={'northwind notes':goal['document']};s.site=goal['site']
    def inherit_choice(s,receipt):
        """Carry a prior selection across a trusted handoff. It cannot answer yes."""
        s.asked=None
        s.carried=None
        if (isinstance(receipt,dict) and receipt.get('ok') is True
                and receipt.get('job')==s.job and s.job
                and type(receipt.get('generation')) is int and isinstance(receipt.get('item'),dict)):
            s.carried=deepcopy(receipt)
            return True
        return False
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
        call,a=s.understand(clean(text))
        if uncertain(text,call):return clarify()
        return s.make(call,a,**k)
    def make(s,call,a,**k):
        ask=lambda why:dict(ok=False,ask=why)
        if not call:return ask('I did not understand all of that.')
        if call=='begin':
            s.asked=s.carried=None
            a={x:re.sub(r'^(?:the|my) ','',y) for x,y in a.items()}
            if a['document'] not in s.documents:return ask(f"Which document is {a['document']}?")
            r=s.c('begin',goal=dict(site=s.site,report=a['report'],document=s.documents[a['document']]),**k);s.job=r.get('job');return r
        if not s.job:return ask('There is no job.')
        if call in ('choose','allow'):
            job=s.job
            view=s.c('status',job=job)
            if (s.job!=job or not isinstance(view,dict) or view.get('ok') is not True
                    or view.get('job')!=job):
                return ask('Which current job?')
            if call=='allow' and view.get('state') in ('ready','done','cancelled'):
                return view
            if not valid(view,job):
                return ask('Which open report question?')
            x=view['choices']
            gen=view['generation']
            basis=stamp(job,gen,view['state'],view.get('pick'),x,view.get('stop_epoch',0))
            w=a.get('which')
            if (s.asked or s.carried or {}).get('stop_epoch',0)!=view.get('stop_epoch',0):
                s.asked=s.carried=None
                if call=='allow' or w=='other':
                    return ask('Please review the selection again after Stop.')
            if call=='allow':
                if not matches(s.asked,view):return ask('Yes to which question?')
                item=x[view['pick']]
                if w and w not in item['by'].casefold().split():return ask('Which team?')
                return s.c('allow',job=job,generation=gen,basis=basis,item=item['id'],**k)
            prior=s.asked or s.carried
            if (prior is not None or w=='other') and not matches(prior,view):
                return ask('The earlier choice is no longer current. Which report?')
            if w=='other' and len(x)!=2:return ask('Which report?')
            if w not in ('other','first','second'):
                n=[i for i,y in enumerate(x) if w in y['by'].casefold().split()]
                if len(n)!=1:return ask('Which one?')
                w=n[0]
            if w=='second' and len(x)<2:return ask('Which report?')
            s.asked=s.carried=None
            r=s.c('choose',job=job,which=WORDS.get(w,w),generation=gen,basis=basis,**k)
            if r.get('ok') and s.job==job and r.get('job',job)==job:
                s.asked=deepcopy(dict(r,job=job))
            return r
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
        if uncertain(text,call):return clarify()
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
        if t=='forget the whole thing':return clarify() if uncertain(text,'cancel') else s.make('cancel',{},**k)
        correcting=t in ('no, the other one','hmm, actually i wanted the other one')
        if uncertain(text,call) or (correcting and '?' in text):return clarify()
        if call in ('status','allow','hush','cancel','take_back'):
            return s.make(call,a,**k)
        if correcting:
            return s.make('choose',dict(which='other'),**k)
        return super().final(text,**k)

class Mixed(Planner):
    """Rules first, and the model only for a sentence they do not understand whole. The person words things freely here, except for the yes."""
    def final(s,text,**k):
        call,a=s.understand(clean(text))
        if uncertain(text,call):return clarify()
        return s.make(call,a,**k) if call else super().final(text,**k)
    def begin(s):s.hear('Could you dig out the Northwind report, file it in the archive, and jot its reference down in the Northwind notes?');return s.job
    def first(s):return s.hear("Let's go with the top one.")
    def other(s):return s.hear('Hmm, actually I wanted the other one.')
    def ask_status(s):return s.hear('How far along are you?')
    def hush(s):return s.hear("You don't need to talk right now.")
    def cancel(s):return s.hear('Forget the whole thing.')
class Stream(Voice):
    """The microphone stays on. Takes the events of a listening front end one by one and never waits for the work: draft, final, interrupt, kws."""
    def __init__(s,c,goal):super().__init__(c,goal);s.asks=[];s.selection=None
    def event(s,e):
        k=e['kind']
        if k=='interrupt':return s.c('hush',job=s.job or '',final=False) # the person talks over the voice
        if k=='kws':
            # HeardRight's own listener. It works on sound, before any sentence is finished.
            if e['word'] in ('ZEPHYR_STOP','ZEPHYR_CANCEL'):s.selection=None
            if e['word']=='ZEPHYR_STOP':return s.c('halt',final=False)
            if e['word']=='ZEPHYR_CANCEL':s.c('halt',final=False);return s.c('cancel',job=s.job) if s.job else None
        if k=='final':return s.sentence(e['text'])
    def sentence(s,text):
        call,a=s.understand(clean(text))
        if re.fullmatch(r'(?:no,? )?(?:i meant? )?the other one',clean(text)):
            call,a='choose',dict(which='other')
        if uncertain(text,call):
            r=clarify()
        elif call=='choose' and s.job:
            # A stale or completed report must never silently redirect a correction to a page.
            if s.selection and a.get('which') in ('first','second','other'):
                r=dict(ok=False,ask='Do you mean the report or a search result?')
            else:
                r=s.make(call,a)
        elif call=='choose' and a.get('which')=='other':
            if not re.fullmatch(r'(?:no,? )?(?:i mean(?:t)? )?(?:the )?other one(?: please)?',clean(text)):
                r=dict(ok=False,ask='Please finish the result choice.')
            elif not s.selection:r=dict(ok=False,ask='Which two results do you mean?')
            else:
                r=s.c('other',selection=s.selection)
                s.selection=r.get('selection') if r.get('ok') else None
        elif call and (s.job or call=='begin'):
            r=s.make(call,a)
        else:
            steps,kind,why=checked(text)
            if kind=='talk':return None
            if kind=='known' and any(mark in text for mark in '?？؟'):
                r=dict(ok=False,ask='Do you want me to carry out this browser command?')
            elif kind=='known':
                r=s.c('do',steps=steps)
                s.selection=r.get('selection') if r.get('ok') else None
            else:
                r=dict(ok=False,ask=why or 'I did not understand all of that.')
        if not r['ok']:s.asks.append((text,r.get('ask') or r.get('why')))
        return r
CALLERS=dict(script=Script,voice=Voice,planner=Planner,mixed=Mixed,guarded=GuardedPlanner)
def selftest():
    made=[]
    items=[dict(id='r17',by='Sales team'),dict(id='r18',by='Finance team')]
    gen,pick=1,None
    def c(call,**k):
        nonlocal gen,pick
        made.append((call,k))
        if call=='choose':
            assert k['generation']==gen
            pick=1-pick if k['which']=='other' else k['which']
            gen+=1
            return dict(ok=True,job='j',generation=gen,item=items[pick])
        return dict(ok=True,job='j',state='choose' if pick is None else 'confirm',
                    generation=gen,pick=pick,choices=items)
    v=Voice(c,dict(site='s',document='d'));v.begin();assert [x[0] for x in made]==['begin'] and made[0][1]['goal']==dict(site='s',report='northwind report',document='d'),made
    v.first();assert made[-1][1]['which']==0;v.other();assert made[-1][1]['which']=='other';v.hear('The sales team.');assert made[-1][1]['which']==0
    v.other();assert pick==1 and gen==5
    # None of these may give a yes, cancel, or start anything.
    for t in('Yes?', 'Cancel?', 'The other one?', 'Yes but not that one.','Yes, archive the sales one.','Yes, no wait.','Yesterday was better.','Cancel my gym membership.','I said yes to the dress.','Do not cancel.','Archive everything.','Okay so what about lunch?','Open the Northwind report, archive it, and delete the rest.'):
        n=[x for x in made if x[0] not in('status','hush')];r=v.hear(t);assert [x for x in made if x[0] not in('status','hush')]==n and not r['ok'],(t,made[-1])
    v.yes(None);assert made[-1][0]=='allow' and made[-1][1]['item']=='r18';print('selftest ok')


class ReportRead:
    """Opt-in for one dedicated report job. Do not apply to an unbound stream."""
    def final(s,text,**k):
        import report_status
        if report_status.requested(text):
            return report_status.answer(s)
        return super().final(text,**k)


class ReportVoice(ReportRead,Voice):
    pass


class ReportGuarded(ReportRead,GuardedPlanner):
    pass


CALLERS.update(report_voice=ReportVoice,report_guarded=ReportGuarded)

if __name__=='__main__':selftest()
