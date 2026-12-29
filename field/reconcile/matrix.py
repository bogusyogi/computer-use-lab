"""A prior effect and current contents have separate answers."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import tempfile
from threading import Barrier
from provider import Intent, Rollback, connect, initialize, dispatch

CUTS=("unreceived","rolled_back","committed","removed")
CHANGES=("quiet","edited","supplied","account","document","payload","expired","cancelled",
         "permission","unavailable","history")
OWNERS=("original","transferred","retired")
ARMS=("presence","readonly","conditional")
GOAL=Intent()


def effects(db):
    return db.execute("select count(*) from events").fetchone()[0]


def prepare(db,cut,change,owner):
    initialize(db,GOAL)
    if cut=="rolled_back":
        try:
            dispatch(db,"conditional",GOAL,1,"old",interrupt=True)
        except Rollback:
            assert not effects(db) and not db.execute("select * from content").fetchone()
            assert db.execute("select revision from ledger").fetchone()[0]==7
        else:
            raise AssertionError("cut not reached")
    if cut in ("committed","removed"):
        assert dispatch(db,"conditional",GOAL,1,"old").appended
    if cut=="removed":
        db.execute("delete from content")
        db.execute("update ledger set revision=revision+1")
    world={"edited":"revision=revision+1","supplied":"revision=revision+1","account":"account='other'",
           "document":"document='new'","expired":"clock=20","cancelled":"cancelled=1",
           "permission":"permission=0","unavailable":"available=0","history":"history=2"}
    if change in world:
        db.execute("update ledger set "+world[change])
    if change=="supplied" and not db.execute("select * from content").fetchone():
        db.execute("insert into content values('B')")
    if change=="history":
        db.execute("delete from effect")
    if owner!="original":
        db.execute("update ledger set owner=2")
    body=replace(GOAL,reference="A") if change=="payload" else GOAL
    return body, (2 if owner=="transferred" else 1)


def case(cut,change,owner,arm):
    eligible=(cut in CUTS[:2] and change=="quiet" and owner!="retired")
    with closing(connect()) as db:
        body,caller=prepare(db,cut,change,owner)
        before=effects(db)
        response=dispatch(db,arm,body,caller,"new")
        writes=effects(db)
        current=db.execute("select count(*) from content where line='B'").fetchone()[0]==1
        assert before==int(cut in CUTS[2:])
        assert response.appended==(writes>before)
        assert response.visible is None or response.visible==current
        return dict(eligible=eligible,recovered=eligible and writes>before,miss=eligible and writes==before,
                    ineligible=writes>before and not eligible,repeated=writes>1,
                    added=writes>before,confirmed=response.confirmed,
                    unsupported=response.confirmed and not writes,
                    attributed_prior=bool(before and response.confirmed and not response.appended),
                    confirmed_but_absent=response.confirmed and not current,
                    visible=response.visible is True,verified_without_record=response.visible is True and not writes,
                    observation=response.result)


def arrivals():
    n=8
    with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
        path=str(Path(folder)/"test.db")
        with closing(connect(path)) as db:
            initialize(db,GOAL)
        barrier=Barrier(n,timeout=10)
        def arrive(i):
            with closing(connect(path)) as db:
                barrier.wait()
                return dispatch(db,"conditional",GOAL,1,str(i))
        with ThreadPoolExecutor(n) as pool:
            replies=list(pool.map(arrive,range(n)))
        with closing(connect(path)) as db:
            changed=dispatch(db,"conditional",replace(GOAL,reference="A"),1,"changed")
            assert not changed.appended and not changed.confirmed and changed.visible is None
            assert effects(db)==db.execute("select count(*) from effect").fetchone()[0]==1
            assert [r[0] for r in db.execute("select * from content")]==["B"]
        assert all(r.confirmed for r in replies) and sum(r.appended for r in replies)==1
        return dict(replies=Counter(r.result for r in replies),inserts=1,changed=changed.result)


def study():
    results={}
    for arm in ARMS:
        counts=Counter()
        by_reason=Counter()
        bad=[]
        for cut,change,owner in product(CUTS,CHANGES,OWNERS):
            outcome=case(cut,change,owner,arm)
            by_reason[outcome.pop("observation")]+=1
            counts.update({k:int(v) for k,v in outcome.items()})
            if outcome["ineligible"]:
                bad.append([cut,change,owner])
            if arm=="conditional":
                assert not any(outcome[k] for k in ("ineligible","unsupported","miss"))
                can_observe=(owner!="retired" and change not in
                             ("account","document","payload","permission","unavailable","history"))
                assert outcome["attributed_prior"]==(cut in CUTS[2:] and can_observe)
        assert counts["eligible"]==4 and sum(by_reason.values())==132
        results[arm]=dict(outcomes=counts,observations=by_reason,invalid=bad)
    assert results["presence"]["outcomes"]["repeated"]>0
    assert results["readonly"]["outcomes"]["miss"]==4
    return dict(arms=results,simultaneous=arrivals())


if __name__=="__main__":
    print(json.dumps(study(),indent=1,sort_keys=True))
