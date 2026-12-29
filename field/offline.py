"""Run the bounded, offline service checks in isolated Python processes. Python 3.11+."""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
# Only trusted, listed Python programs. The audit hook catches accidental effects.
BOOT="""
import pathlib,runpy,sys,tempfile
def guard(event,args):
    if event.startswith(('socket.','subprocess.','urllib.','os.exec','os.spawn','os.fork','os.posix_spawn',
                         'os.kill','os.system','webbrowser.')):
        raise RuntimeError('offline field suite refused '+event)
sys.addaudithook(guard)
with tempfile.TemporaryDirectory(dir='field') as td:
    tempfile.tempdir=str(pathlib.Path(td).resolve())
    script=sys.argv.pop(1)
    sys.argv[0]=script
    sys.path.insert(0,str(pathlib.Path(script).resolve().parent))
    runpy.run_path(script,run_name='__main__')
"""

# file, positional arguments, and byte-exact reference where applicable
CHECKS={
    "drafts":(
        ("field/drafts/history.py",(),"field/drafts/history.json"),
        ("field/drafts/cases.py",(),"field/drafts/after.json"),
        ("field/drafts/cases.py",("test",),None),
        ("field/drafts/test_grade.py",(),None)),
    "allowance":(
        ("field/allowance/views.py",(),"field/allowance/views.json"),
        ("field/allowance/test_views.py",(),None),
        ("field/allowance/replay.py",(),"field/allowance/after.json"),
        ("field/allowance/test_note.py",(),None)),
    "wake":(
        ("field/wake/verify_store.py",(),None),
        ("field/wake/verify_join.py",(),None),
        ("field/wake/evidence.py",(),"field/wake/evidence.json"),
        ("field/wake/test_wake.py",(),None)),
    "channel":(
        ("field/channel/replay.py",(),"field/channel/before.json"),
        ("field/channel/paired.py",(),"field/channel/after.json"),
        ("field/channel/test_channels.py",(),None)),
    "navigation":(
        ("field/navigation/replay.py",(),"field/navigation/after.json"),
        ("field/navigation/questions.py",(),"field/navigation/questions-after.json"),
        ("field/handoff/jobs.py",(),"field/navigation/handoff.json"),
        ("field/navigation/test_navigation.py",(),None)),
    "listener":(
        ("field/listener/legacy.py",(),"field/listener/after.json"),
        ("field/listener/test_listener.py",(),None)),
    "caller":(
        ("journey/callers.py",("selftest",),None),
        ("field/handoff/grade.py",(),"field/handoff/results.json"),
        ("field/status/score.py",(),"field/status/results.json"),
        ("field/status/test_status.py",(),None),
        ("field/dialogue/client.py",(),"field/dialogue/after.json"),
        ("field/dialogue/wired.py",(),"field/dialogue/wired.json")),
    "effects":(
        ("journey/test_receipts.py",(),None),
        ("journey/test_dispatch.py",("Checks.test_claim",),None),
        ("field/archive/claims.py",(),"field/archive/after.json"),
        ("field/archive/history.py",(),"field/archive/history.json"),
        ("field/archive/test_claims.py",(),None),
        ("field/prompts/legacy.py",(),"field/prompts/after.json"),
        ("field/prompts/prompts.py",(),"field/prompts/results.json"),
        ("field/prompts/test_profiles.py",(),None),
        ("field/reconcile/retry.py",(),"field/reconcile/after.json"),
        ("field/outcome/cancel.py",(),"field/outcome/after.json"),
        ("field/outcome/correction.py",(),"field/outcome/correction-after.json"),
        ("field/outcome/test_recovery.py",(),None),
        ("field/outcome/verify.py",(),None)),
}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",choices=tuple(CHECKS),action="append")
    args=parser.parse_args()
    failed=total=0
    for group in args.only or CHECKS:
        for name,extra,expected in CHECKS[group]:
            total+=1
            title=" ".join((name,)+extra)
            try:
                child=subprocess.run([sys.executable,"-I","-S","-B","-X","utf8","-c",BOOT,name,*extra],
                                     cwd=ROOT,capture_output=True,timeout=120)
            except subprocess.TimeoutExpired:
                print("FAIL",title,"timed out",flush=True)
                failed+=1
                continue
            if child.returncode:
                failed+=1
                print("FAIL",title,child.returncode,flush=True)
                print(child.stderr.decode("utf-8","replace")[-1800:],flush=True)
            elif expected and child.stdout.replace(b"\r\n",b"\n")!=(ROOT/expected).read_bytes().replace(b"\r\n",b"\n"):
                print("FAIL",title,"differs from",expected,flush=True)
                failed+=1
            else:
                print("PASS",title,flush=True)
    print(total-failed,"of",total,"programs passed")
    return int(bool(failed))


if __name__=="__main__":
    raise SystemExit(main())
