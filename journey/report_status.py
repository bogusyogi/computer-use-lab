"""Optional read route for a dedicated report conversation. No model or action API."""
import re
import unicodedata

SUBJECT = r"(?:it|this|that|(?:the|this|that|my) (?:current )?(?:job|task|report|archive))"
NOTE = r"(?:(?:the|that|my|this) (?:note|reference|line))"
PROGRESS = (
    r"(?:(?:tell me )?(?:what(?:'s| is) (?:happening|going on|left|the (?:current )?status)"
    r"|where (?:are we|we are)|how (?:far (?:along are you|have (?:we|you) (?:got|gotten))|is it going)"
    r"|how's it going|what remains|what (?:have you|has been) (?:done|finished))"
    r"|how about (?:a |the )?update|are (?:we|you) (?:done|finished|there yet)"
    r"|(?:(?:give|show) me (?:a |the )?|can i (?:get|have) (?:a |the )?|any )?"
    r"(?:updates?|news|progress|(?:status|progress)(?: update)?))"
    r"(?: (?:on|with|for|of) "+SUBJECT+r")?"
)
EFFECT = (
    r"(?:(?:is|was|has) "+SUBJECT+r" (?:been )?(?:still )?(?:done|finished|running|cancelled|canceled|in progress|archived|pending|complete|stopped)"
    r"|(?:did|have) you (?:finish(?:ed)?|cancel(?:led|ed)?|archive[d]?|stop(?:ped)?)(?: "+SUBJECT+r")?"
    r"|are you (?:still )?working on "+SUBJECT
    +r"|(?:did|have) you (?:save[d]?|write|written|add(?:ed)?) "+NOTE
    +r"|(?:is|was|has) "+NOTE+r" (?:been )?(?:saved|written|added)"
    r"|(?:did|has) (?:the )?(?:save|archive) (?:go|gone) through)(?: yet)?"
)


def requested(words):
    if type(words) is not str or not words or len(words)>220:
        return False
    text=unicodedata.normalize("NFKC",words).casefold().replace("’","'")
    text=re.sub(r"\s+"," ",text).strip(" .?!")
    text=re.sub(r",\s+"," ",text)
    text=re.sub(r"^(?:(?:can|could|would|will) you )?(?:please )?| please$","",text)
    return bool(re.fullmatch(PROGRESS,text) or re.fullmatch(EFFECT,text))


_STATES={
    "working":"The report search is pending.", "choose":"Waiting for a selection.",
    "confirm":"Waiting for approval.", "ready":"The job has pending work.",
    "done":"The job completed.", "cancelled":"The job was cancelled.", "stopped":"The job stopped."
}
_WORDS={
    "archive":{
        "proven":"The archive was verified.", "not sent":"The archive was held.",
        "sent":"The archive is unconfirmed.", "unknown":"The archive is unconfirmed.",
    },
    "save":{
        "proven":"The note was verified.", "not done":"The note was not verified.",
        "partial":"The file changed. The open note needs checking.",
        "prompt":"A save prompt was reported. The note is unconfirmed.",
        "sent":"The note is unconfirmed.", "unknown":"The note is unconfirmed.",
    }
}


def project(job,view):
    """Return only typed job evidence. No raw labels, reasons, paths or speech history."""
    if (not isinstance(job,str) or not job or not isinstance(view,dict)
            or view.get("ok") is not True or view.get("job")!=job
            or type(view.get("generation")) is not int or view["generation"]<=0
            or type(view.get("state")) is not str or view["state"] not in _STATES):
        return None
    steps=view.get("steps")
    if not isinstance(steps,dict) or not set(steps)<=set(_WORDS):
        return None
    states={}
    for operation,entry in steps.items():
        if (not isinstance(entry,dict) or type(entry.get("state")) is not str
                or entry["state"] not in _WORDS[operation]):
            return None
        states[operation]=entry["state"]
    goal=view.get("goal")
    if "goal" in view:
        if type(goal) is not dict or type(goal.get("effects")) is not dict:
            return None
        for step,req in (("archive","archive"),("save","note")):
            proof=goal["effects"].get(req)
            if type(proof) is not dict or (states.get(step)=="proven")!=(proof.get("outcome")=="verified"):
                return None
    phase=view["state"]
    if "save" in states and states.get("archive")!="proven":
        return None
    if phase=="done" and states.get("save")!="proven":
        return None
    if phase in ("working","choose","confirm") and states:
        return None
    parts=[_STATES[phase]]
    if "worker" in view and type(view["worker"]) is not bool:
        return None
    if phase in ("working","ready") and view.get("worker") is False:
        parts.append("No active worker was observed.")
    for operation in ("archive","save"):
        if operation in states:
            parts.append(_WORDS[operation][states[operation]])
        elif phase in ("stopped","cancelled"):
            parts.append("No "+("archive" if operation=="archive" else "note")+" attempt is recorded.")
    if goal and goal["effects"]["note"].get("permission")=="review":
        parts.append("The note needs fresh approval.")
    return dict(ok=True,job=job,generation=view["generation"],state=phase,
                steps={k:dict(state=v) for k,v in states.items()},answer=" ".join(parts))


def answer(client):
    job=client.job
    if not job:
        return dict(ok=False,ask="Which report job do you mean?")
    try:
        view=client.c("status",job=job)
    except (TimeoutError,ConnectionError,OSError):
        return dict(ok=False,why="Status is unavailable.")
    result=project(job,view)
    if client.job!=job or not result:
        return dict(ok=False,why="The current status could not be verified.")
    return result
