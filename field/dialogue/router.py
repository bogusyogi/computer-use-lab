"""Offline proposals only. No service, transport, model or action imports."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Binding:
    job: str
    generation: int
    item: str
    document: str
    owner: str = 'fixture'

@dataclass(frozen=True)
class Proposal:
    kind: str
    binding: Binding | None = None

def route(words, pinned, current, phase, live, options):
    text = ' '.join(words.casefold().replace('’', "'").split()).rstrip('.?!')
    if text in ('stop talking', "you don't need to talk right now"):
        return Proposal('hush')
    if not pinned or not current or not current.job or pinned.job != current.job or pinned.owner != current.owner:
        return Proposal('ask_job')
    if re.fullmatch(r"what('s| is) happening|how far along are you|any progress|status( update)?", text):
        return Proposal('read_status', current)
    if text in ('cancel that','forget the whole thing'):
        return Proposal('request_cancel',current)
    if phase in ('accepted','cancelled'):
        return Proposal('read_status',current)
    if pinned != current or not live or not current.document or phase != 'pending':
        return Proposal('ask_refresh')
    if text in ('no, the other one','hmm, actually i wanted the other one'):
        if len(options)!=2 or len(set(options))!=2 or current.item not in options:
            return Proposal('ask_choice')
        other = next(i for i in options if i != current.item)
        # A proposed selection needs a new generation from the service.
        return Proposal('ask_approval_' + other, current)
    if text == 'yes, archive the finance one':
        if current.item != 'r18':
            return Proposal('ask_refresh')
        return Proposal('validate',current)
    return Proposal('ask_clarify')
