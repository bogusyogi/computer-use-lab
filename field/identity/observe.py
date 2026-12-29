"""Mock provider. No code in this module interacts with an operating system."""
from dataclasses import dataclass,replace


@dataclass(frozen=True)
class View:
    # Stable logical state and the permissions to use it
    session:str='session'
    account:str='user'
    document:str='doc-A'
    revision:int|None=7
    record:str='row-9'
    operation:str='preview'
    permitted:bool=True
    prompt:bool=False
    stopped:bool=False
    controller:int=3
    question:int=4
    qualified:bool=True
    # Presentation hierarchy: OS identifiers are reused
    pid:int=21
    born:int=500
    window:int|None=5
    window_birth:int=11
    tab:str='tab-A'
    tab_birth:int=1
    active_tab:str='tab-A'
    front:int=5
    control_lease:int|None=14
    # Hints with no authority
    title:str='Report'
    path:str='notes'
    location:int=30


def transition(v,event):
    if event=='quiet':
        return v
    if event in ('user_input','focus_away_and_back','tab_away_and_back'):
        return replace(v,control_lease=v.control_lease+1 if v.control_lease is not None else None)
    updates={
        'unrelated_title':dict(title='Notes'),
        'row_moved':dict(location=50),
        'control_recycled':dict(record='row-13'),
        'relabelled':dict(operation='another operation'),
        'different_focus':dict(front=8),
        'tab_changed':dict(active_tab='tab-B'),
        'provider_restart_same_pid':dict(born=551),
        'window_recreated_same_id':dict(window_birth=12),
        'tab_reopened_same_url':dict(tab_birth=2),
        'process_changed':dict(pid=42,born=552),
        'window_closed':dict(window=None),
        'permission_revoked':dict(permitted=False),
        'different_account':dict(account='second'),
        'session_changed':dict(session='new_login'),
        'document_replaced_same_path':dict(document='doc-B'),
        'draft_changed':dict(revision=8 if v.revision is not None else None),
        'unresolved_modal':dict(prompt=True),
        'explicit_stop':dict(stopped=True),
        'controller_replaced':dict(controller=5),
        'unknown_document_revision':dict(revision=None),
        'stale_question':dict(question=6),
        'no_focus_history':dict(control_lease=None),
        'route_no_longer_qualified':dict(qualified=False)
    }
    return replace(v,**updates[event])
