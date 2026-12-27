"""The host's own memory of what a person asked for. Stored before any grant exists.

One finished utterance is one intention, and gets one authorization, whichever controller carries it out and however often it
is retried. Saying the same words again is a new utterance. Partial speech never becomes an intention.
"""
import re,sqlite3
NEGATED=re.compile(r"\b(don'?t|do not|never|not|no|without|instead of|rather than|unless|except)\b")
CANCEL=re.compile(r"\b(cancel|stop|wait|hold on|never ?mind|forget (it|that)|scratch that|undo)\b")
UNSURE=re.compile(r"\b(maybe|might|should i|would it|what if|if|when|after|later|tomorrow)\b|\?")
PRESS=re.compile(r"^(?:please |ok |okay |and |now |then )*(?:press|click|push|hit) (?:the )?([a-z]+(?: \d+)?)(?: button)?(?: now| please| again| once more)*$")
def read(text,known):
    """known holds the controls that exist now. A word that names none of them is a question, not an action."""
    # Returns (kind, object). Deterministic, and it refuses more than it accepts: a wrong reading costs an action.
    t=re.sub(r'\s+',' ',text.lower().replace('’',"'")).strip(' .!,')
    if CANCEL.search(t):return 'cancel',None
    if NEGATED.search(t) or UNSURE.search(t):return 'ask',None
    m=PRESS.match(t)
    return ('press',m.group(1).replace(' ','-')) if m and m.group(1).replace(' ','-') in known else ('ask',None)
class Intents:
    def __init__(self,path,known):
        self.known=known
        self.db=sqlite3.connect(path,isolation_level=None)
        self.db.execute('pragma synchronous=full')
        self.db.execute('create table if not exists intent(utterance text primary key,words text not null,kind text not null,object text,state text not null)')
    def hear(self,utterance,text,final):
        """The same utterance delivered twice is one intention. Different words under a used name are refused."""
        if not final:return dict(state='listening')
        old=self.db.execute('select words,state,object from intent where utterance=?',(utterance,)).fetchone()
        if old:return dict(state=old[1] if old[0]==text else 'conflict',object=old[2])
        kind,obj=read(text,self.known)
        state=dict(press='granted',cancel='cancel',ask='ask')[kind]
        self.db.execute('insert into intent values(?,?,?,?,?)',(utterance,text,kind,obj,state))
        return dict(state=state,object=obj)
    def authorization(self,utterance):
        r=self.db.execute("select state from intent where utterance=?",(utterance,)).fetchone()
        if not r or r[0]!='granted':raise ValueError('no such intention')
        return 'intent-'+utterance
