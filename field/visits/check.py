"""Schedule permutations and rejection tests on metadata alone. No application or model."""
from collections import Counter
from dataclasses import replace
from itertools import permutations
import json
from pathlib import Path
import sys
import unittest
from resolve import Answer, Control, History, Question, Request, Scope, View, Visit, candidate

S=Scope("owner","account","browser","tab","list","session")
Q=Question(S,"which-one",0,50)
KEYS=("a","b","c")


def view(order):
    return View(Q,tuple(order),tuple(Control("show-"+k,k,"view",True) for k in order),True,True)


def history(order):
    events=[]
    for record in order:
        events.append(Visit(S,len(events)+1,"visit",record,True))
        events.append(Visit(S,len(events)+1,"return","list",True))
    return History(tuple(events),len(events),True,40)


def cross():
    scores={k:Counter() for k in ("display_for_history","pop_on_return","stored_position",
                                   "scoped_visits","visible_position","ambiguous")}
    def grade(method,result,want):
        scores[method]["exact" if result==want else "unneeded_hold" if result is None else "wrong"]+=1
    for visits in permutations(KEYS):
        tape=history(visits)
        stack=[]
        for step in tape.events:
            if step.kind=="return":stack.pop()
            else:stack.append(step.record)
        for layout in permutations(KEYS):
            obs=view(layout)
            for n in range(3):
                chronological=visits[n]
                visible=layout[n]
                grade("display_for_history",visible,chronological)
                grade("pop_on_return",stack[n] if n<len(stack) else None,chronological)
                grade("stored_position",layout[KEYS.index(chronological)],chronological)
                for label,mode,want in (("scoped_visits","visit",chronological),
                                       ("visible_position","screen",visible),
                                       ("ambiguous","either",visible if visible==chronological else None)):
                    choice=candidate(Request(Q,mode,n+1),obs,obs,tape,5)
                    grade(label,choice.record,want)
                    assert choice==(Answer("candidate",want,"show-"+want) if want else Answer("clarify"))
    return {k:dict(v) for k,v in scores.items()}


def public_examples():
    path=Path(__file__).resolve().parents[2]/"requests/pointing3.jsonl"
    examples={r["id"]:r for r in map(json.loads,path.read_text().splitlines())}
    # Grammar and object/control bindings supplied by the test author after disclosure.
    x=examples["s014"]
    order=[str(o["n"]) for o in x["screen"]]
    visits=[str(e["n"]) for e in x["before"] if e["did"]=="click"]
    h=history(visits)
    answer=candidate(Request(Q,"visit",2),view(order),view(order),h,5)
    assert answer.record==str(x["want"])=="4"
    results={"s014":dict(with_evidence=answer.record,without_history=candidate(
        Request(Q,"visit",2),view(order),view(order),None,5).reason)}
    for uid,verb,req in (("s097","submit",Request(Q,"screen",1,verb="submit")),
                         ("s119","delete",Request(Q,"remaining",None,(1,),"delete"))):
        r=examples[uid]
        objects=tuple(str(o["n"]) for o in r["screen"] if o["kind"]!="button")
        buttons=tuple(str(o["n"]) for o in r["screen"] if o["kind"]=="button")
        relations=tuple(Control(b,a,verb,True) for a,b in zip(objects,buttons,strict=True))
        shown=View(Q,objects,relations,True,True)
        missing=replace(shown,controls=())
        linked=candidate(req,shown,shown,None,5)
        unlinked=candidate(req,missing,missing,None,5)
        if uid=="s097":
            assert linked.control==str(r["want"])=="2"
            assert unlinked.reason=="relation"
        else:
            assert r["want"]=="ask" and linked.reason==unlinked.reason=="clarify"
        results[uid]=dict(with_evidence=linked.control or linked.reason,without_relation=unlinked.reason)
    return results


class References(unittest.TestCase):
    def setUp(self):
        self.v=view(KEYS)
        self.h=history(("c","a","b"))
        self.r=Request(Q,"visit",2)

    def decision(self,**diff):
        return candidate(**dict(dict(request=self.r,first=self.v,current=self.v,history=self.h,now=10),**diff))

    def held(self,**diff):
        ans=self.decision(**diff)
        self.assertNotEqual(ans.reason,"candidate")
        self.assertIsNone(ans.record)
        self.assertIsNone(ans.control)

    def test_reflow(self):
        moved=view(("b","c","a"))
        self.assertEqual(self.decision(current=moved),Answer("candidate","a","show-a"))
        self.held(current=moved,request=Request(Q,"screen",1))
        self.held(current=view(("a2","b","c")))
        self.held(current=view(("b","c")))
        self.held(current=view(("a","a","b")))

    def test_scope(self):
        for attr in ("owner","account","surface","tab","document","session"):
            stale=replace(S,**{attr:"new"})
            self.held(current=replace(self.v,question=replace(Q,scope=stale)))
            self.held(history=replace(self.h,events=(replace(self.h.events[0],scope=stale),*self.h.events[1:])))
        for changed in (replace(Q,prompt="other"),replace(Q,stop=1),replace(Q,stop=False)):
            self.held(current=replace(self.v,question=changed))
        self.held(now=50)
        self.held(now=-1)

    def test_log(self):
        events=self.h.events
        for partial in (events[:-1],events[1:],events[::-1],(replace(events[0],confirmed=False),*events[1:]),
                        (replace(events[0],number=True),*events[1:]),(events[0],events[0],*events[2:])):
            self.held(history=replace(self.h,events=partial))
        self.held(history=replace(self.h,complete=False))
        self.held(history=replace(self.h,high=7))
        self.held(now=40)
        self.assertEqual(self.decision(now=39).record,"a")
        self.assertEqual(self.decision(history=history(("b","b","c"))).record,"b")
        self.assertEqual(self.decision(history=None,request=Request(Q,"screen",1)).record,"a")

    def test_control(self):
        first=self.v.controls[0]
        for ctrl in (replace(first,enabled=False),replace(first,key="new"),replace(first,verb="submit"),
                     replace(first,record="b")):
            self.held(current=replace(self.v,controls=(ctrl,*self.v.controls[1:])))
        self.held(current=replace(self.v,controls=(*self.v.controls,replace(first,key="other"))))
        both=replace(self.v,controls=(*self.v.controls,Control("edit","a","edit",True)))
        self.assertEqual(self.decision(first=both,current=both).control,"show-a")
        self.assertEqual(self.decision(first=both,current=both,request=replace(self.r,verb="edit")).control,"edit")

    def test_input(self):
        for number in (False,True,-1,0,4,None,1.0,"1"):
            self.held(request=replace(self.r,rank=number))
        self.held(request=replace(self.r,mode="guess"))
        self.held(request=replace(self.r,exclude=(True,)))
        self.held(request=replace(self.r,exclude=(1,)))
        self.held(request=replace(self.r,exclude=(4,)))
        self.held(current=replace(self.v,complete=False))
        self.held(current=replace(self.v,ordered=False),request=Request(Q,"screen",1))
        self.held(request=Request(Q,"remaining",1,(2,3)))
        self.assertEqual(self.decision(request=Request(Q,"remaining",None,(2,3))).record,"a")


if __name__=="__main__":
    if sys.argv[1:]==["test"]:unittest.main(argv=[sys.argv[0]])
    else:print(json.dumps(dict(permutations=cross(),examples=public_examples()),indent=2))
