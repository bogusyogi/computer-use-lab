"""Compare AppDocument.add on controlled desktop observations. Never access a real app or document."""
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"journey"))
import desk

START="Draft\nKeep me"
REF="REF-42"
END=START+"\n"+REF+"\n"
DUPLICATE=END+REF+"\n"
GOOD={"existing","ordinary","draft_has_line","blank","crlf","trailing"}
CASES=("existing","ordinary","draft_has_line","blank","crlf","trailing","absent_before","absent_after",
       "existing_absent","existing_old_live","existing_extra","existing_duplicate","duplicate_before",
       "duplicate_after","lost_original","changed_after","lost_reference","extra_newline",
       "disk_replaced","helper_failed","invalid_reference","disk_disagrees","no_file")


class Desktop:
    """A saved draft and operating system boundary entirely in memory."""
    def __init__(self,case):
        self.case=case
        self.live=START
        self.disk="Draft\n"
        self.expected=END
        self.writes=[]
        self.ref=REF
        self.clock=0
        self.phase=0
        if case.startswith("existing"):
            self.disk=self.live=END
        if case=="existing_old_live":self.live=START
        if case=="existing_extra":self.live+="Another line"
        if case=="existing_duplicate":self.disk=self.live=DUPLICATE
        if case=="duplicate_before":self.live=DUPLICATE
        if case=="draft_has_line":self.live=END
        if case=="blank":
            self.disk=self.live=""
            self.expected=REF+"\n"
        if case=="trailing":
            self.live=START+"\n\n"
            self.expected=self.live+REF+"\n"
        if case=="crlf":self.live=START.replace("\n","\r\n")
        if case=="invalid_reference":self.ref=REF+"\nmore"
        if case=="disk_disagrees":self.disk="Someone else\n"
        if case in ("absent_before","existing_absent"):self.live=None

    def read_text(self,**_):
        if self.case=="no_file":raise FileNotFoundError
        return self.disk.replace("\r\n","\n")

    def read_bytes(self):
        return self.read_text().encode()

    def now(self):
        self.clock+=.25
        return self.clock

    def basis(self,path):
        return "different" if self.case=="disk_disagrees" else "base"

    def save(self):
        self.phase+=1
        self.writes.append("save")
        self.disk=self.live
        c=self.case
        if c=="absent_after":self.live=None
        if c=="duplicate_after":self.live=self.disk=DUPLICATE
        if c=="lost_original":self.live=self.disk=REF+"\n"
        if c=="changed_after":self.live+="Another line"
        if c=="lost_reference":self.live=self.disk=START
        if c=="extra_newline":self.live+="\n"
        if c=="disk_replaced":self.disk="Other contents\n"+REF+"\n"
        return 1

    def append(self,h,text):
        self.writes.append("append")
        if self.live is None:return False
        self.live+=text
        return True

    def call(self,args,**kwargs):
        cmd=args[1]
        out=""
        if cmd=="shows":
            if self.case=="helper_failed":
                return SimpleNamespace(stdout="",stderr="unreadable",returncode=1)
            out="no window" if self.live is None else self.live.replace("\r\n","\n")
        elif cmd=="settle":
            self.writes.append("settle")
            if self.live is not None:self.disk=self.live
        elif cmd=="add":
            self.writes.append("add")
            if self.live is not None:
                if args[3] not in self.disk.splitlines():
                    self.live=self.disk+("" if not self.disk or self.disk.endswith("\n") else "\n")+args[3]+"\n"
                self.save()
            else:self.disk+=args[3]+"\n"
        else:raise ValueError("unexpected command")
        return SimpleNamespace(stdout=out,returncode=0,stderr="")

    def run(self,platform):
        with ExitStack() as stack:
            interface=dict(
                WIN=platform=="Notepad",seen=self.basis,Path=lambda _:self,
                os=SimpleNamespace(path=SimpleNamespace(exists=lambda _:self.case!="no_file")),
                subprocess=SimpleNamespace(run=self.call,TimeoutExpired=TimeoutError),
                time=SimpleNamespace(time=self.now,monotonic=self.now,sleep=lambda _:None),
                editor_binding=lambda path,h:None if self.live is None else (9,23 if self.phase and self.case=="switched" else 22),
                window=lambda path:None if self.live is None else 9,
                shows=lambda h:None if self.case=="helper_failed" else self.live,
                append=self.append,send=lambda *a:self.save())
            for name,value in interface.items():
                stack.enter_context(patch.object(desk,name,value,create=True))
            result=desk.AppDocument("not-a-real-document","base").add(self.ref)
        visible=self.live is not None and self.live.replace("\r\n","\n")==self.expected
        return dict(wanted=self.case in GOOD,confirmed=result=="",calls=self.writes,
                    state_matches=visible and self.disk.replace("\r\n","\n")==self.expected)

def replay():
    return {platform:{case:Desktop(case).run(platform) for case in CASES}
            for platform in ("TextEdit","Notepad")}


class Evidence(unittest.TestCase):
    def test_replaced_editor(self):
        row=Desktop("switched").run("Notepad")
        self.assertFalse(row["confirmed"])
        self.assertTrue(row["state_matches"])
        self.assertEqual(row["calls"],["append","save"])

    def test_observations(self):
        for platform,schedules in replay().items():
            for case,row in schedules.items():
                with self.subTest(platform=platform,case=case):
                    self.assertEqual(row["wanted"],row["confirmed"])
                    if row["confirmed"]:self.assertTrue(row["state_matches"])
                    if case.startswith("existing") or case in ("absent_before","disk_disagrees",
                            "helper_failed","invalid_reference","duplicate_before","no_file"):
                        self.assertFalse(row["calls"])
                    self.assertLessEqual(row["calls"].count("add")+row["calls"].count("append"),1)
                    self.assertLessEqual(row["calls"].count("save"),1)


if __name__=="__main__":
    def offline(event,args):
        if event.startswith(("socket.","os.system","os.exec","subprocess.","webbrowser.")):
            raise RuntimeError("no real dispatch")
    sys.addaudithook(offline)
    if sys.argv[1:]==["test"]:unittest.main(argv=[sys.argv[0]])
    else:print(json.dumps(replay(),indent=1))
