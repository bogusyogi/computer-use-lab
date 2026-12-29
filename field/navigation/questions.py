"""Punctuation pairs from existing typed stream examples. Never import the browser runner."""
from collections import Counter
from pathlib import Path
import ast
import json
import sys
from replay import GOAL, HERE, Stream, offline


def classify(words):
    calls=[]
    def record(op,**fields):
        calls.append(op)
        assert op=="do"
        return dict(ok=True,ids=list(range(1,len(fields["steps"])+1)))
    s=Stream(record,GOAL)
    result=s.sentence(words)
    if calls:return "queued"
    return "ask" if (result or {}).get("ask") else "ignore"


def main():
    astree=ast.parse((HERE.parents[1]/"journey/stream.py").read_text())
    texts=sorted({n.args[0].value for n in ast.walk(astree)
                  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="F"
                  and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str)})
    s=Stream(None,GOAL)
    include=[w for w in texts if s.understand(w.lower().rstrip(".?!"))[0] is None]
    rows=[dict(words=w,plain=classify(w),question=classify(w.rstrip(".")+"?")) for w in include]
    # Same punctuation, now part of an intended search query. Measure the price of holding it.
    query=[classify(w) for w in ("Search for what time is it?", "Search for where is Mars?",
                                "Search for what does that mean?")]
    return dict(rows=rows,question_as_search_text=Counter(query))


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps(main(),indent=1))
