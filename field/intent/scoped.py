"""No authority. Process complete utterances or use the existing relation candidate."""
import re
from unicodedata import normalize as unicode_normalize
from interpreter import Intent,normalize,decide,parse,load_state
from resolve import check_view
from transfer import classify

KINDS={'image','tab','link','video','button'}
RANK='first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth'
RESTRICTED=re.compile(r'\b(?:skip|miss|except|exclude|not|same|again|only|next|without|nor|either|both|times?|instead|or|also|and|bigger|smaller)\b')
BASIC=set(('the a one number image picture tab link video button selectable item from very far bottom top left right '
           'start end before after up in down to of this that it just most recently last final previous different '
           'distinct i had on viewed opened chose visited selected tapped clicked want cannot remember which '
           'show open no wait correction actually sorry make please was take me back').split()+RANK.split('|')+
            'one two three four five six seven eight nine ten'.split())


def title(x):
    if not isinstance(x,str) or not x.strip():return None
    return unicode_normalize('NFC',x.strip()).casefold()


def names(screen):
    return {'object-'+str(o['n']):o['text'] for o in screen}


def read_named(op,a,b,labels_a,labels_b):
    """A provider supplies the object, exact title and control mapping for both views."""
    q=a.question
    if not 0<=2<q.deadline or not title(op.label):return 'hold'
    refs=[]
    for view,labels in ((a,labels_a),(b,labels_b)):
        if check_view(view,q) or type(labels) is not dict or set(labels)!=set(view.order):return 'hold'
        if any(title(v) is None for v in labels.values()):return 'hold'
        matched=[k for k,t in labels.items() if title(t)==title(op.label)]
        if len(matched)!=1:return 'hold'
        controls=[c for c in view.controls if c.record==matched[0] and c.verb=='view']
        if len(controls)!=1 or not controls[0].enabled:return 'hold'
        refs.append((matched[0],controls[0].key))
    if refs[0]!=refs[1]:return 'hold'
    return int(refs[0][0].split('-')[-1])


def typed(row,op,a,b,h,old,current):
    if op.mode=='title':return read_named(op,a,b,old,current)
    return decide(row,'typed',op,(a,b,h))[0]


def simple(row):
    text=normalize(row['said'])
    if not text:return False
    if len({o['kind'] for o in row['screen']})!=1:return False
    if any(ev['did']!='click' for ev in row['before']):return False
    if RESTRICTED.search(text):return False
    role=row['screen'][0]['kind']
    if role not in KINDS:return False
    if any(w in KINDS and w!=role for w in text.split()):return False
    if re.fullmatch(r'(?:the )?(?:tab|link|video|image|picture) named [a-z]+',text):return True
    return set(text.split())<=BASIC


def guarded(row):
    if simple(row):
        op=parse(row['said'])
        if op and op.mode=='title':
            a,h=load_state(row)
            m=names(row['screen'])
            return typed(row,op,a,a,h,m,m)
        if op:return classify(row,'past')[0]
    return classify(row,'relations')[0]


def filtered(row,complete=True,changed=None):
    """Parse a deliberate single-clause form and project the evidenced type before indexing."""
    if not complete:return 'hold'
    text=normalize(row['said'])
    roles={o['n']:o['kind'] for o in row['screen']}
    if len(roles)!=len(row['screen']):return 'hold'
    roles_b=roles if changed is None else changed
    if roles_b!=roles:return 'hold'
    if any(ev['did']!='click' or ev['n'] not in roles for ev in row['before']):return 'hold'
    if re.fullmatch(r'(?:the )?(?:'+RANK+r') one',text) and len(set(roles.values()))>1:return 'ask'
    m=re.fullmatch(r'(?:the )?(?:'+RANK+r')(?: to last)? (image|tab|video|link|button|selectable item) (?:from the (?:left|right)|i opened)',text)
    if not m:return guarded(row)
    scope=m[1]
    keep=lambda k:roles[k] in KINDS and (scope=='selectable item' or roles[k]==scope)
    # This projection is permitted only on the complete synthetic history.
    group=[o for o in row['screen'] if keep(o['n'])]
    history=[e for e in row['before'] if keep(e['n'])]
    if not group:return 'hold'
    op=parse(text)
    if op is None or op.mode not in ('visit','screen'):return 'ask'
    return decide(row|{'screen':group,'before':history},'typed',op)[0]
