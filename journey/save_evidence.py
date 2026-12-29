"""Typed provider signals for the CUA laboratory. Never infer a prompt from text."""
from dataclasses import dataclass
from enum import Enum
from uuid import uuid4


class Signal(Enum):
    REFUSED = "not done"  # provider positively established that it did not write
    PROMPT = "prompt"     # provider observed UI requiring user attention


@dataclass(frozen=True)
class Query:
    read_id: str
    job: str
    document: str
    identity: str
    reference: str


@dataclass(frozen=True)
class Evidence:
    query: Query
    same_document: bool
    prompt_cleared: bool
    draft_preserved: bool
    disk_count: int
    live_count: int


def resolve(doc,job,document,identity,ref):
    """Require current, positive evidence from a cooperating provider, never a guessed button."""
    if not all(type(s) is str and s for s in (job,document,identity,ref)):
        return False
    query=Query(uuid4().hex,job,document,identity,ref)
    try:
        reply=doc.inspect_prompt(query)
    except Exception:
        return False
    return (type(reply) is Evidence and type(reply.query) is Query
            and reply.query==query and reply.same_document is True
            and reply.prompt_cleared is True and reply.draft_preserved is True
            and type(reply.disk_count) is int and reply.disk_count==1
            and type(reply.live_count) is int and reply.live_count==1)


def profile(doc):
    """Pin a provider's evidence contract at admission. A weaker reader cannot replace it."""
    family=getattr(doc,"save_profile",None)
    if family is None:
        family=type(doc).__module__+"."+type(doc).__qualname__
    if type(family) is not str or not family:
        raise ValueError("missing provider profile")
    return family,int(callable(getattr(doc,"inspect_prompt",None)))
