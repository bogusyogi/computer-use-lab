"""Shared preconditions for lab report questions. A stamp is not authority."""
import hashlib
import json


def stamp(job,generation,state,pick,choices,stop_epoch=0):
    fields=["report-question-v2",job,generation,state,pick,choices,stop_epoch]
    data=json.dumps(fields,sort_keys=True,allow_nan=False,separators=(",",":")).encode()
    return hashlib.sha256(data).hexdigest()


def valid(view,job):
    if not isinstance(view,dict) or view.get("ok") is not True or view.get("job")!=job:
        return False
    gen=view.get("generation")
    if type(view.get("stop_epoch",0)) is not int or view.get("stop_epoch",0)<0:
        return False
    if type(gen) is not int or gen<1:
        return False
    options=view.get("choices")
    if not isinstance(options,list) or not options:
        return False
    if not all(isinstance(v,dict) and isinstance(v.get("id"),str) and v["id"]
               and isinstance(v.get("by"),str) and v["by"] for v in options):
        return False
    if len({v["id"] for v in options})!=len(options):
        return False
    i=view.get("pick")
    return ((view.get("state")=="choose" and i is None) or
            (view.get("state")=="confirm" and type(i) is int and 0<=i<len(options)))


def matches(prompt,view):
    # Call only after valid(view,job).
    return (isinstance(prompt,dict) and prompt.get("job")==view["job"]
            and type(prompt.get("generation")) is int and prompt["generation"]==view["generation"]
            and type(prompt.get("stop_epoch",0)) is int
            and prompt.get("stop_epoch",0)==view.get("stop_epoch",0)
            and view["state"]=="confirm" and prompt.get("item")==view["choices"][view["pick"]])
