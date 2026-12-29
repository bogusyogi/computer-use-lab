"""Read-only typed candidates. This module has no parser, action API, clock or ambient state."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Scope:
    owner: str
    account: str
    surface: str
    tab: str
    document: str
    session: str


@dataclass(frozen=True)
class Question:
    scope: Scope
    prompt: str
    stop: int
    deadline: int


@dataclass(frozen=True)
class Visit:
    scope: Scope
    number: int
    kind: str
    record: str
    confirmed: bool


@dataclass(frozen=True)
class History:
    events: tuple[Visit, ...]
    # High watermark is supplied by the observer, independently of the returned event slice.
    high: int
    complete: bool
    deadline: int


@dataclass(frozen=True)
class Control:
    key: str
    record: str
    verb: str
    enabled: bool


@dataclass(frozen=True)
class View:
    question: Question
    # Each entry is the same stable resource ID including its semantic revision.
    order: tuple[str, ...]
    controls: tuple[Control, ...]
    complete: bool
    ordered: bool


@dataclass(frozen=True)
class Request:
    question: Question
    mode: str   # visit, screen, either or remaining
    rank: int | None
    exclude: tuple[int, ...] = ()
    verb: str = "view"


@dataclass(frozen=True)
class Answer:
    reason: str
    record: str | None = None
    control: str | None = None


def key(x):
    return type(x) is str and bool(x.strip())


def valid_question(q):
    return (type(q) is Question and type(q.scope) is Scope and key(q.prompt)
            and all(key(s) for s in vars(q.scope).values())
            and type(q.stop) is int and q.stop>=0 and type(q.deadline) is int and q.deadline>0)


def unpack(history,scope,now):
    if (type(history) is not History or history.complete is not True or
            type(history.deadline) is not int or now>=history.deadline or
            type(history.events) is not tuple or type(history.high) is not int or
            history.high!=len(history.events)):
        return None
    visits=[]
    for index,event in enumerate(history.events,1):
        if (type(event) is not Visit or event.scope!=scope or event.confirmed is not True
                or type(event.number) is not int or event.number!=index or not key(event.record)
                or event.kind not in ("visit","return")):
            return None
        if event.kind=="visit":visits.append(event.record)
    return visits


def check_view(v,q):
    if type(v) is not View or not valid_question(v.question) or v.question!=q:return "scope"
    if v.complete is not True or type(v.order) is not tuple or type(v.controls) is not tuple:return "coverage"
    if not all(key(i) for i in v.order) or len(set(v.order))!=len(v.order):return "object"
    if any(type(c) is not Control or not key(c.key) or not key(c.verb) or not key(c.record)
           or c.record not in v.order or type(c.enabled) is not bool for c in v.controls):return "relation"
    if len({c.key for c in v.controls})!=len(v.controls):return "relation"


def choose(request,view,visits):
    mode=request.mode
    if (mode!="visit" or request.exclude) and view.ordered is not True:return Answer("order")
    if any(i>len(view.order) for i in request.exclude):return Answer("exclude")
    excluded={view.order[i-1] for i in request.exclude}
    available=[o for o in view.order if o not in excluded]
    if mode=="remaining":
        if len(available)!=1:return Answer("clarify")
        obj=available[0]
    else:
        n=request.rank
        if mode in ("visit","either"):
            if visits is None or len(visits)<n:return Answer("history")
            obj=visits[n-1]
        if mode in ("screen","either"):
            if len(view.order)<n:return Answer("order")
            if mode=="either" and view.order[n-1]!=obj:return Answer("clarify")
            obj=view.order[n-1]
    if obj not in available:return Answer("excluded" if obj in excluded else "object")
    controls=[c for c in view.controls if c.record==obj and c.verb==request.verb]
    if len(controls)!=1 or not controls[0].enabled:return Answer("relation")
    return Answer("candidate",obj,controls[0].key)


def candidate(request,first,current,history,now):
    """The caller must independently establish intent, authority, scope and provider provenance."""
    if (type(request) is not Request or not valid_question(request.question)
            or type(now) is not int or now<0 or now>=request.question.deadline):
        return Answer("question")
    if (request.mode not in ("visit","screen","either","remaining") or not key(request.verb)
            or type(request.exclude) is not tuple or any(type(i) is not int or i<1 for i in request.exclude)
            or (request.rank is not None if request.mode=="remaining" else
                type(request.rank) is not int or request.rank<1)):
        return Answer("request")
    visits=unpack(history,request.question.scope,now) if request.mode in ("visit","either") else None
    old=None
    for v in (first,current):
        failure=check_view(v,request.question)
        if failure:return Answer(failure)
        new=choose(request,v,visits)
        if new.reason!="candidate":return new
        if old is not None and old!=new:return Answer("changed")
        old=new
    return old
