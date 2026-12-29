"""Exercise host continuity with explicit, simulated observations and an inert receipt sink."""
from contextlib import contextmanager
from dataclasses import replace
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"recovery"))
from wake import Host, Observation, Receipt, Target, NS

SCOPE=dict(actor="owner",account="work",chat="report",verb="send")
URL="https://fixture.invalid/send"
MESSAGE=dict(id="id",to="fixture",body="reference")
BODY=json.dumps(MESSAGE,separators=(",",":")).encode()
TARGET=Target("target","owner","work","grant-1","report-2")
BASE=Observation("host-1",2_000_000_000*NS,50*NS,"old",TARGET,True,False)
EXPIRES=BASE.wall_ns//NS+10
FAULTS=("missing","clock_unverified","host_boot","target","instance","principal","account","grant",
        "surface","pending","missing_pending","wall_back","elapsed_back","wall_expiry","elapsed_expiry",
        "bad_clock_type","observation_error")


def offline(event,args):
    if event.startswith(("socket.","urllib.","subprocess.","os.kill","os.system")):
        raise AssertionError("inert wake test only")


class Sample:
    def __init__(self):
        self.value=BASE

    def __call__(self):
        if self.value=="error":raise RuntimeError("fixture unavailable")
        return self.value

    def fresh(self,instance="new"):
        self.value=replace(BASE,instance=instance,wall_ns=BASE.wall_ns+NS,elapsed_ns=BASE.elapsed_ns+NS)

    def alter(self,name):
        v=self.value
        if name=="missing":self.value=None
        elif name=="observation_error":self.value="error"
        elif name in ("target","principal","account","grant","surface"):
            field="machine" if name=="target" else name
            self.value=replace(v,target=replace(v.target,**{field:"changed"}))
        else:
            change=dict(clock_unverified=dict(clock_verified=False),host_boot=dict(boot="other"),
                        instance=dict(instance="old"),pending=dict(pending=True),missing_pending=dict(pending=None),
                        wall_back=dict(wall_ns=BASE.wall_ns-1),elapsed_back=dict(elapsed_ns=BASE.elapsed_ns-1),
                        wall_expiry=dict(wall_ns=EXPIRES*NS),elapsed_expiry=dict(elapsed_ns=BASE.elapsed_ns+10*NS),
                        bad_clock_type=dict(elapsed_ns=True))
            self.value=replace(v,**change[name])


class Sink:
    def __init__(self):
        self.receipts=[]

    def submit(self,operation,binding):
        self.receipts.append(Receipt(operation,binding))

    def read(self,operation):
        return self.receipts[-1] if self.receipts else None


@contextmanager
def fixture():
    with TemporaryDirectory(dir=HERE) as d:
        sample=Sample()
        sink=Sink()
        host=Host(Path(d)/"host","one",sample,sink)
        host.approval.issue(SCOPE,URL,MESSAGE,EXPIRES)
        host.budget.create(2)
        assert host.enroll(SCOPE,URL,BODY)==1
        yield host,sample,sink


def trial(position,fault):
    with fixture() as (host,sample,sink):
        sample.fresh()
        if position=="wake" and fault:sample.alter(fault)
        epoch=host.wake(1,"new")
        if position=="last_look" and fault:sample.alter(fault)
        stale=host.submit(1,SCOPE,URL,BODY)
        current=host.submit(2,SCOPE,URL,BODY)
        return dict(cut=position,change=fault or "none",issued=epoch,old=stale,
                    fresh=current,observed=len(sink.receipts),remaining=host.status()["remaining"])


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps([trial(stage,change) for stage in ("wake","last_look")
                      for change in (None,)+FAULTS],indent=1))
