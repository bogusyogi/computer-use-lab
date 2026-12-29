"""Join the pinned upstream task runner to the host experiment with a synthetic receiver."""
import hashlib
import json
from pathlib import Path
import tempfile
from store import Store, upstream, copy_db, SOURCE, HERE
from evidence import fixture, SCOPE, BODY, URL

TASK="one"
CASES=("fresh","older_charge","spent","stop","new_account","unverified_clock","later_surface",
       "admitted_lost","admitted_live","late_stop","accepted_lost","acknowledged")


def trial(case):
    with tempfile.TemporaryDirectory(dir=HERE) as data,fixture() as (host,observe,sink):
        live=Store(Path(data)/"original",create=True)
        live.create_task(TASK,"fixture job","sequential")
        restored=Store(Path(data)/"replacement",create=True)
        result=dict(case=case)

        def count(store,runner,epoch,request):
            r=host.record_request(epoch,request)
            if r=="counted":
                store.reserve_model_request(TASK,runner,2)
                store.record_audit(TASK,runner,{"request":request})
            return r

        def snapshot():
            copy_db(live.path,restored.path)

        def stop():
            live.queue_control(TASK,"user-stop","stop")
            host.stop()

        def resume():
            # The source runner remains open throughout. No token leaves its Store.
            with restored.runner(TASK,recover=True) as new:
                prior=restored.read_task(TASK)
                assert any(e["kind"]=="interrupted" for e in restored.events(TASK))
                result.update(copy_requests=prior["used_requests"],copy_controls=len(prior["requests"]))
                observe.fresh()
                if case=="new_account":observe.alter("account")
                if case=="unverified_clock":observe.alter("clock_unverified")
                epoch=host.wake(1,"new")
                result["new_owner"]=epoch
                result["stale_count"]=host.record_request(1,"old-worker")
                result["stale_effect"]=host.submit(1,SCOPE,URL,BODY)
                result["old_id"]=count(restored,new,epoch,"first") if epoch else "held"
                if case in ("older_charge","spent"):
                    result["new_id"]=count(restored,new,epoch,"replacement")
                if case=="later_surface":observe.alter("surface")
                # This fixture requires a new planning grant on the spent and older-charge cases.
                ready=result.get("new_id",result["old_id"])=="counted"
                result["fresh_effect"]=host.submit(epoch,SCOPE,URL,BODY) if ready else "held"
                result["readback"]=host.reconcile()
                result["new_store_total"]=restored.read_task(TASK)["used_requests"]

        with live.runner(TASK) as old:
            if case in ("admitted_lost","admitted_live","late_stop","accepted_lost","acknowledged"):
                assert count(live,old,1,"first")=="counted"
                original_submit=sink.submit
                def checkpoint(operation,binding):
                    if case=="accepted_lost":
                        original_submit(operation,binding)
                        snapshot()
                        raise TimeoutError
                    if case=="acknowledged":
                        original_submit(operation,binding)
                        return
                    snapshot()
                    if case=="admitted_lost":raise TimeoutError
                    if case=="late_stop":stop()
                    resume()  # overlap the replacement with an outstanding host call
                    original_submit(operation,binding)
                sink.submit=checkpoint
                result["source_effect"]=host.submit(1,SCOPE,URL,BODY)
                if case=="acknowledged":snapshot()
                if case not in ("admitted_live","late_stop"):resume()
            else:
                snapshot()
                if case in ("spent","older_charge"):assert count(live,old,1,"first")=="counted"
                if case=="spent":assert count(live,old,1,"second")=="counted"
                if case=="stop":stop()
                resume()
            source=live.read_task(TASK)
            result.update(source_controls=len(source["requests"]),source_requests=source["used_requests"],
                          final=host.status(),accepted=len(sink.receipts))
        return result


if __name__=="__main__":
    assert hashlib.sha256(Path(upstream.__file__).read_bytes()).hexdigest()==SOURCE
    print(json.dumps([trial(case) for case in CASES],indent=1))
