"""Replay the same channel switches. The onset now survives delivery through another caller."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from field.channel.replay import Schedule, run, offline, CASES, GOAL, Stream
from listener import Listener, PageCorrection


class Bound(Schedule):
    def page(self):
        super().page()
        self.current=PageCorrection(self.svc,self.selection)

    def report(self):
        self.stream=Stream(self.call,GOAL)
        job=self.call("begin",goal=GOAL|dict(report="report"))["job"]
        self.stream.job=self.caller.job=job
        self.jobs.append(job)
        self.worker()
        self.current=Listener(self.svc,job)
        self.question=self.current.final(self.current.onset(),"The first one.")
        assert self.question["ok"]
        self.surface="report"

    def open_turn(self):
        self.tag=self.current.onset()
        assert self.tag

    def deliver(self,words):
        return self.current.final(self.tag,words)


if __name__=="__main__":
    sys.addaudithook(offline)
    print(json.dumps({k:run(Bound,k) for k in CASES},indent=1))
