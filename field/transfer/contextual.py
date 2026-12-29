"""Experimental dialogue-only client. Use the offline scorer with an inert job recorder."""
import re
from callers import GuardedPlanner, Planner, clean

SUBJECT = r"(?:it|this|that|(?:the|this|that|my) (?:current )?(?:job|task|report|archive))"
OBJECT = r"(?:it|this|that|(?:the|this|that|my) (?:(?:whole|entire|current) )?(?:job|task))"
READ = (
    r"(?:what(?:'s| is) (?:happening|going on|the (?:current )?status)|"
    r"(?:give|show) me (?:a |the )?(?:status|progress) update|"
    r"(?:tell me )?where (?:are we|we are)|"
    r"how (?:is it going|far (?:along are you|have (?:we|you) (?:got|gotten))|about (?:a |the )?update)|"
    r"how's it going|are (?:we|you) (?:done|finished|there yet)|"
    r"(?:any )?(?:updates?|news|progress|(?:status|progress)(?: update)?)"
    r")(?: (?:on|with|for|of) "+SUBJECT+r")?"
)
QUERY = (
    r"(?:(?:is|was|has) "+SUBJECT+r" (?:been )?(?:still )?(?:done|finished|running|cancelled|canceled|in progress|archived)"
    r"|(?:did|have) you (?:finish|finished|cancel|cancelled|archive|archived)(?: "+SUBJECT+r")?"
    r"|are you (?:still )?working on "+SUBJECT+r")(?: yet)?"
)
RETRACT = r"(?:(?:revoke|withdraw) (?:my |the )?(?:permission|approval)|i (?:withdraw|revoke) my (?:permission|approval)|(?:i )?take (?:that|it) back|no don't|(?:don't|do not) archive it)"
MUTE = r"(?:(?:stop|pause) (?:talking|speaking|reading aloud|(?:the )?narration)|(?:be )?quiet|hush)"
CANCEL = r"(?:cancel|(?:cancel|call off|forget) "+OBJECT+r"|stop (?:working on )?(?:the |this |that |my )(?:current )?(?:job|task)|forget the whole thing)"
SELECT = (r"(?:(?:no|actually|hmm) )*(?:i (?:mean|meant|wanted) )?"
          r"(?:(?:choose|pick|take|use|select|switch to|make it) )?(?:the )?"
          r"(other|first|second|[a-z]+)(?: (one|report|team))?(?: instead)?")
NON_COMMAND = (
    r"(?:(?:don't|do not) (?:cancel|switch|stop)\b.*|"
    r"(?:i (?:didn't|did not|was|am not|don't)|i'm not|she said|they said|nobody told|no need to|it's too early for)\b.*|"
    r"the (?:first|second|other) one (?:was|is|looks|seems) .+)"
)


def parse(words):
    t = re.sub(r",\s+", " ", clean(words))
    polite = re.match(r"^(?:can|could|would|will) you (?:please )?", t)
    if polite:
        t=t[polite.end():]
    t = re.sub(r"^please | please$", "", t)
    if re.fullmatch(READ, t) or re.fullmatch(QUERY, t) or re.fullmatch(
            r"can i (?:get|have) (?:a |the )?(?:progress|status) update", t):
        return 'status', None
    if ('?' in words and not polite) or re.search(r"\b(?:but|unless|except|or|then)\b",t):
        return 'clarify', None
    if re.fullmatch(RETRACT, t):
        return 'take_back', None
    if re.fullmatch(NON_COMMAND, t):
        return 'ignore', None
    if re.fullmatch(MUTE, t) or t=="you don't need to talk right now":
        return 'hush', None
    if re.fullmatch(CANCEL, t) or re.fullmatch(r"never mind cancel "+OBJECT,t):
        return 'cancel', None
    pick = re.fullmatch(SELECT, t)
    named = re.match(r'^(?:choose|pick|take|use|select|switch to) ',t)
    if pick and (named or pick[1] in ('first','second','other') or pick[2] in ('team','one')):
        return 'choose', pick[1]
    if not polite and '?' not in words:
        yes = re.fullmatch(r"(?:yes|yeah|yep|okay|ok|go ahead|do it)(?: (?:go ahead|do it|archive it|archive (?:the )?([a-z]+) one))?",t)
        if yes or t=='go ahead and do it':
            return 'allow', yes[1] if yes else None
    if re.search(r"\b(?:yes|okay|cancel|change|approval|another|other|others|one|stop|switch|instead|archive)\b",t):
        return 'clarify', None
    return 'defer', None


def question(text):
    return dict(ok=False, ask=text)


def matches(prompt, view):
    i = view.get('pick')
    return (prompt and prompt.get('job')==view.get('job')
            and prompt.get('generation')==view.get('generation')
            and type(i) is int and 0<=i<len(view['choices'])
            and prompt.get('item')==view['choices'][i])


class Contextual(GuardedPlanner):
    """Handle a single active job. Never registered for live jobs."""
    def final(self, text, **kwargs):
        op,arg = parse(text)
        if op=='defer':
            # The scorer traps this boundary. Never substitute a canned reply.
            return Planner.final(self,text,**kwargs)
        if op=='ignore':
            return dict(ok=True, ignored=True)
        if op=='clarify':
            return question('Which single change do you want?')
        job = self.job
        if not job:
            return question('Which job do you mean?')
        if op=='hush':
            return self.c(op,job=job)
        view = self.c('status',job=job)
        if (not view.get('ok') or view.get('job')!=job or self.job!=job
                or type(view.get('generation')) is not int or not view.get('state')):
            return question('Which job is current?')
        gen,state = view['generation'],view['state']
        if op=='status' or (op=='allow' and state in ('ready','done','cancelled')):
            return view
        if op in ('cancel','take_back'):
            if state in ('cancelled','done'):
                return view
            if op=='take_back' and state!='ready':
                return question('Which approval do you want to withdraw?')
            self.asked=None
            return self.c(op,job=job,generation=gen)
        choices = view.get('choices')
        if not isinstance(choices,list) or not choices or not all(
                isinstance(item,dict) and isinstance(item.get('by'),str) and
                isinstance(item.get('id'),str) and item['id'] for item in choices):
            return question('Which current report do you mean?')
        if len({item['id'] for item in choices})!=len(choices):
            return question('Which unique report do you mean?')
        if op=='choose' and self.asked and not matches(self.asked,view):
            return question('The previous choice has changed. Which report now?')
        if op=='allow' or arg=='other':
            if state!='confirm' or not matches(self.asked,view):
                return question('Please review the current selection. Which report?')
        if op=='allow':
            selected=choices[view['pick']]
            if arg and arg not in selected['by'].casefold().split():
                return question('The team differs. Which report should I use?')
            return self.c('allow',job=job,generation=gen,item=selected['id'],**kwargs)
        if state not in ('confirm','choose'):
            return question('Which open choice do you mean?')
        if arg=='other':
            if len(choices)!=2:
                return question('Which of the reports?')
            i=1-view['pick']
        elif arg in ('first','second'):
            i=int(arg=='second')
        else:
            found=[n for n,item in enumerate(choices) if arg in item['by'].casefold().split()]
            if len(found)!=1:
                return question('Which team?')
            i=found[0]
        if i>=len(choices):
            return question('Which available report?')
        self.asked=None
        picked=self.c('choose',job=job,generation=gen,which=i)
        if not picked.get('ok') or picked.get('generation')!=gen+1 or picked.get('item')!=choices[i]:
            return question('The choice changed. Which report now?')
        self.asked=dict(picked,job=job)
        return picked
