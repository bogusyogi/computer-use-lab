"""Create a byte-matched handoff from a pinned repository tree or check its extracted copy."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import zipfile

ROOT=Path(__file__).resolve().parents[1]
DIR="CUA-Lab/"
EXACT={
    "LOG.md","REVIEW.md","START-HERE.md","tabs/main.swift","sight/sight.py","sight/eyes.py","compare/src/main.rs","together/src/main.rs",
    "control/control.py","control/wire.py","control/test_wire.py","fixes/guard.js","fixes/claim.py",
    "requests/POINT-SPEC.md","requests/SPEC.md","requests/calls.py","requests/dev.tsv","requests/heldout.tsv",
    "requests/plan.py","requests/whole.py","requests/point.py","requests/pointing.jsonl","requests/pointing2.jsonl",
    "requests/pointing3.jsonl","requests/same.py","requests/train/clues-new.tsv","requests/train/rules/dev.jsonl",
    "results/final/sight.json","results/final/fixes/guard.txt","results/final/requests/whole.txt",
    "review/audit/AUDIT.md","review/audit/SEND-TO-CUA.md","review/audit/NOCA-CUA.md",
    "review/audit/recount.py","review/audit/recount.txt","review/audit/approval_probe.txt"
}
RECORDS=set("desktop eyes fixes front guard journey mapstudy narrow noca point point2 point3 record requests rivals rivals-desk rivals-web same speech tabs textedit-why together winfocus".split())


def check(condition,message):
    if not condition:raise ValueError(message)


def choose(name):
    if name in EXACT:return True
    path=PurePosixPath(name)
    parts=path.parts
    if parts[:2]==("review","audit"):return False
    if parts[:2]==("results","final"):
        return len(parts)>=4 and parts[2] in RECORDS and path.suffix in {".json",".jsonl"}
    if name.startswith("results/pilots/sight/"):return name.endswith(".json")
    return (parts[0] in {"field","journey","research","mapstudy","review","recovery"} and
            (path.suffix in {".py",".md",".mjs",".js",".html",".json",".jsonl",".sha256",".tsv",".swift"} or
             name in {"mapstudy/reps-win","mapstudy/reps-mac"}))


def safe(name):
    p=PurePosixPath(name)
    return (p.as_posix()==name and p.parts and not p.is_absolute() and ".." not in p.parts and
            not any(c in name for c in ("\\","\n","\r",":","\x00")))


def local(name):
    check(safe(name),"bad member name")
    path=ROOT/name
    check(path.resolve()==path and path.is_file(),name)
    return path.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Guide(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.links=[]
        self.sections=0
        self.radios=set()
        self.tables=0
    def handle_starttag(self,tag,attrs):
        m=dict(attrs)
        check(tag not in ("script","object","form","video","audio","iframe","link","img"),tag)
        if "id" in m:
            check(m["id"] not in self.ids,"duplicate id")
            self.ids.add(m["id"])
        if tag=="a":self.links.append(m["href"])
        if tag=="h2" and "id" in m:self.sections+=1
        if tag=="table":self.tables+=1
        if tag=="input" and m.get("type")=="radio":self.radios.add(m["aria-controls"])


def inspect(files):
    check(EXACT<=files.keys(),str(EXACT-files.keys()))
    check("review/guide.html" in files and "journey/service.py" in files,"missing entry point")
    guide=Guide()
    guide.feed(files["review/guide.html"].decode("utf-8"))
    guide.close()
    check(guide.sections==12 and len(guide.radios)==10 and guide.radios<=guide.ids,"guide navigation")
    links=0
    for name,data in files.items():
        if name=="review/guide.html":
            refs=guide.links
        elif name.endswith(".md"):
            refs=re.findall(r"\]\(([^)\s]+)",data.decode("utf-8"))
        else:continue
        for ref in refs:
            if "://" in ref or ref.startswith("mailto:"):continue
            target,_,anchor=ref.partition("#")
            if target:
                end=posixpath.normpath(posixpath.join(posixpath.dirname(name),target))
                check(end in files,f"{name} -> {end}")
            elif name=="review/guide.html":
                check(anchor in guide.ids,ref)
            links+=1
    ids=[]
    for group in re.findall(r"^\| ([0-9–]+) \|",files["review/TRACKER.md"].decode(),re.M):
        n=list(map(int,group.split("–")))
        ids.extend(range(n[0],n[-1]+1))
    check(ids==list(range(1,63)),"coverage rows")
    return dict(files=len(files),local_links=links,chapters=guide.sections,tables=guide.tables,
                examples=len(guide.radios),coverage=len(ids))


def verify(data):
    records={}
    for line in data.decode().splitlines():
        value,name=line.split("  ",1)
        check(re.fullmatch("[0-9a-f]{64}",value) and safe(name) and name not in records,"manifest entry")
        records[name]=value
    return records


def validate(files,data):
    check({p:sha(b) for p,b in files.items()}==verify(data),"bundle does not match manifest")
    return inspect(files)


def build(index,commit,output):
    tree=json.loads(index.read_bytes())
    check(not tree.get("truncated",True) and re.fullmatch("[a-f0-9]{40}",tree["sha"]),"incomplete tree")
    check(re.fullmatch("[a-f0-9]{40}",commit),"need a pinned commit")
    files={}
    for item in tree["tree"]:
        p=item["path"]
        if item["type"]!="blob" or not choose(p):continue
        check(item["mode"] in ("100644","100755") and p not in files,p)
        b=local(p)
        check(hashlib.sha1(b"blob %d\0"%len(b)+b).hexdigest()==item["sha"],"checkout differs at "+p)
        files[p]=b
    files["SOURCE.md"]=(f"# Pinned source\n\n[Computer Use Lab at {commit}](https://github.com/bogusyogi/computer-use-lab/tree/{commit})\n\n"
                        f"Branch `codex/cua-continuation-ee88617`. Git tree `{tree['sha']}`.\n\n"
                        "This is a selected snapshot. Every file except this provenance note and the manifest matches a regular Git blob. "
                        "Use [Start here](START-HERE.md) and [the register](review/TRACKER.md) to distinguish current code, earlier evidence and remaining qualifications.\n").encode()
    manifest="".join(f"{sha(files[k])}  {k}\n" for k in sorted(files)).encode()
    check(not output.exists(),"choose a new archive path")
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,b in sorted({**files,"MANIFEST.sha256":manifest}.items()):
            item=zipfile.ZipInfo(DIR+name,(2026,12,29,0,0,0))
            item.external_attr=0o100644<<16
            z.writestr(item,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(output) as z:
        check(z.testzip() is None,"CRC failure")
        names=z.namelist()
        check(len(names)==len(files)+1 and len(set(names))==len(names),"member count")
        saved={name:z.read(DIR+name) for name in files}
        check(saved==files,"readback mismatch")
        receipt=validate(saved,z.read(DIR+"MANIFEST.sha256"))
    print(json.dumps(dict(**receipt,commit=commit,sha256=sha(output.read_bytes()),bytes=output.stat().st_size)))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tree",type=Path,help="complete recursive GitHub tree response for the commit")
    ap.add_argument("--commit")
    ap.add_argument("--output",type=Path,default=ROOT/"CUA-Lab-Handoff.zip")
    ap.add_argument("--verify",action="store_true",help="verify all listed files after extraction")
    opts=ap.parse_args()
    if opts.verify:
        data=local("MANIFEST.sha256")
        print(json.dumps(validate({p:local(p) for p in verify(data)},data)))
    elif opts.tree and opts.commit:
        build(opts.tree,opts.commit,opts.output)
    else:
        ap.error("use --verify or supply both --tree and --commit")
