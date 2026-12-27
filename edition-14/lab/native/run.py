"""Reproduce the disposable native Mousepad AT-SPI trial on Debian Linux."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import random
import secrets
import shutil
import subprocess as sp
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
TRIALS = ("stable", "unchecked", "guard", "gap", "after", "reselect")
TEXT = ["April 01", "cafe\u0301", "मराठी", "漢字かな", "عربي 123", "Δ 🛩️ 👩🏾‍🔬"]
VERSIONS = ("mousepad", "at-spi2-core", "libatk-bridge2.0-0t64", "libgtk-3-0t64",
            "xserver-xorg-core", "xserver-xorg-video-dummy")


@contextmanager
def child(args, **kwargs):
    p = sp.Popen(args, **kwargs)
    try:
        yield p
    finally:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(3)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()


def execute(extra=()):
    if os.geteuid() == 0:
        raise RuntimeError("Run as an unprivileged user on a disposable Linux host")
    with tempfile.TemporaryDirectory(prefix="mousepad-study-") as temp:
        path = Path(temp)
        runtime = path / "runtime"
        runtime.mkdir(mode=0o700)
        auth = path / "auth"
        auth.touch(mode=0o600)
        number = next(n for n in random.SystemRandom().sample(range(111, 990), 64)
                      if not Path(f"/tmp/.X{n}-lock").exists()
                      and not Path(f"/tmp/.X11-unix/X{n}").exists())
        display = f":{number}"
        env = dict(HOME=temp, TMPDIR=temp, PATH="/usr/bin:/bin", LC_ALL="C.UTF-8",
                   DISPLAY=display, XAUTHORITY=str(auth), XDG_RUNTIME_DIR=str(runtime),
                   GDK_BACKEND="x11", GSETTINGS_BACKEND="memory")
        shutil.copyfile(HERE / "dummy.conf", path / "dummy.conf")
        opts = dict(cwd=path, env=env)
        sp.run(["xauth", "-q"], input=f"add {display} . {secrets.token_hex(16)}\n",
               text=True, check=True, **opts)
        xorg = ["/usr/lib/xorg/Xorg", display, "-config", str(path / "dummy.conf"),
                "-logfile", str(path / "dummy.log"), "-auth", str(auth),
                "-nolisten", "tcp", "-noreset", "-novtswitch", "-sharevts"]
        with child(xorg, **opts) as server:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Private dummy display failed")
                if sp.run(["xdpyinfo"], **opts, stdout=sp.DEVNULL,
                          stderr=sp.DEVNULL).returncode == 0:
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError("Private Xorg startup timed out")
            if extra in (('--tools',),('--study12','paired')):
                with child(["dbus-run-session","--","/usr/bin/python3","-B",str(HERE/"run.py"),
                            "--worker",str(server.pid),*extra],stdout=sp.PIPE,text=True,**opts) as proc:
                    for line in proc.stdout:
                        if line.strip()=="LAB_DONE":break
                        if line.startswith('LAB_RPC '):
                            print(line[8:],end='',flush=True)
                    if proc.wait()!=0: raise RuntimeError('isolated server stopped')
                return
            sp.run(["dbus-run-session", "--", "/usr/bin/python3", "-B", str(HERE / "run.py"),
                    "--worker", str(server.pid), *extra], check=True, **opts)
            return json.loads((path / "measurements.json").read_text())


def worker(pid, isolation=False, mapping=False, commands=False, tools=False, observe=False, transfer=False,blind=None,study12=None):
    # Refuse to attach to an ambient desktop when this module is run directly.
    root = Path.cwd()
    if (not root.name.startswith("mousepad-study-") or os.environ["HOME"] != str(root)
            or str(root / "dummy.conf").encode() not in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            or not os.environ.get("DBUS_SESSION_BUS_ADDRESS")):
        raise RuntimeError("Worker requires the private Xorg and dbus-run-session launcher")
    from gi.repository import Gio, GLib

    def raw(bus, ref, interface, method, sig=None, *args):
        params = GLib.Variant(sig, args) if sig else None
        return bus.call_sync(*ref, interface, method, params, None, 0, 2000, None).unpack()[0]

    props = "org.freedesktop.DBus.Properties"
    session = Gio.bus_get_sync(Gio.BusType.SESSION)
    service = ("org.a11y.Bus", "/org/a11y/bus")
    session.call_sync(*service, props, "Set", GLib.Variant("(ssv)",
                      ("org.a11y.Status", "IsEnabled", GLib.Variant("b", True))),
                      None, 0, 2000, None)
    addr = raw(session, service, service[0], "GetAddress")
    flags = Gio.DBusConnectionFlags
    bus = Gio.DBusConnection.new_for_address_sync(addr, flags.AUTHENTICATION_CLIENT | flags.MESSAGE_BUS_CONNECTION)
    registry = ("org.a11y.atspi.Registry", "/org/a11y/atspi/accessible/root")
    daemon = ("org.freedesktop.DBus", "/org/freedesktop/DBus")

    def call(ref, interface, *args):
        return raw(bus, ref, "org.a11y.atspi." + interface, *args)

    def role(ref):
        return call(ref, "Accessible", "GetRoleName")

    def name(ref):
        return raw(bus, ref, props, "Get", "(ss)", "org.a11y.atspi.Accessible", "Name").strip()

    def children(ref):
        return call(ref, "Accessible", "GetChildren")

    def tree(ref):
        yield ref
        if role(ref) not in ("menu bar", "button", "text", "separator"):
            for c in children(ref):
                yield from tree(c)

    def find_app(proc, labels):
        for _ in range(100):
            if proc.poll() is not None:
                raise RuntimeError("Mousepad exited during launch")
            for app in children(registry):
                try:
                    if raw(bus, daemon, daemon[0], "GetConnectionUnixProcessID", "(s)", app[0]) != proc.pid:
                        continue
                    nodes = list(tree(app))
                    books = [x for x in nodes if role(x) == "page tab list"]
                    if len(books) == 1 and list(map(name, children(books[0]))) == labels:
                        return books[0], nodes
                except GLib.Error:
                    continue   # dying previous process or unfinished startup
            time.sleep(.05)
        raise RuntimeError("Expected private Mousepad tabs did not appear")

    if isolation or mapping or commands or tools or observe or transfer or blind or study12:
        import isolation_study

        def apps(pid):
            for x in children(registry):
                try:
                    if raw(bus, daemon, daemon[0], "GetConnectionUnixProcessID", "(s)", x[0]) == pid:
                        yield x
                except GLib.Error:
                    continue

        if study12:
            sys.path.insert(0, str(HERE.parent / 'subject'))
            import suite
            suite.measure(study12,root,child,apps,role,name,children,call,session,raw,daemon,bus)
            return
        if blind:
            sys.path.insert(0,str(HERE.parent/'blind'))
            if blind.startswith('geany:'):
                import geany_check as trial
                blind=blind[6:]
            elif blind.startswith('race:'):
                import race as trial
                blind=blind[5:]
            else:
                import trial
            trial.measure(root,child,apps,role,name,children,call,session,raw,daemon,Path(blind))
            return
        if tools or observe or transfer:
            sys.path.insert(0,str(HERE.parent/'map'))
            sys.path.insert(0,str(HERE.parent/'tools10'))
            if transfer:
                import transfer as transfer_lab
                transfer_lab.measure(root,child,apps,role,name,children,call,session,raw,daemon)
                return
            import native_server
            native_server.measure(root,child,apps,role,name,children,call,session,raw,daemon,observe)
            return
        if commands:
            sys.path.insert(0,str(HERE.parent/'map'))
            import actions
            actions.measure(root,child,apps,role,name,children,call,session,raw,daemon)
            return
        if mapping:
            sys.path.insert(0,str(HERE.parent/'map'))
            import native_map
            native_map.measure(root,child,apps,role,name,children,call,bus,raw,registry,daemon)
            return
        isolation_study.measure(root, child, apps, tree, role, name, children, call, TEXT, VERSIONS)
        return

    def trial(idx, arm, payload):
        folder = root / str(idx)
        folder.mkdir()
        paths = [folder / n for n in ("first.txt", "second.txt")]
        old = [f"first {idx}\n", f"second {idx}\n"]
        new = [f"{payload} {idx}\n", f"draft {idx}\n"]

        def disks():
            return [path.read_bytes().decode("utf-8") for path in paths]

        for path, content in zip(paths, old):
            path.write_text(content)
        def autosaves():
            records = []
            for path in (folder / ".local/share/Mousepad").glob("autosave-*"):
                try:
                    value = path.read_bytes()
                except FileNotFoundError:
                    continue
                records.append(dict(size=len(value), target=new[0].encode() in value,
                                    sibling=new[1].encode() in value))
            return records

        with child(["mousepad", "--disable-server", *paths],
                   env=dict(os.environ, HOME=str(folder))) as proc:
            book, nodes = find_app(proc, [p.name for p in paths])
            tabs = children(book)
            views = []
            for tab in tabs:
                (view,) = (x for x in tree(tab) if role(x) == "text")
                views.append(view)
            (save,) = (x for x in nodes if role(x) == "button" and name(x) == "Save")

            def texts():
                return [call(v, "Text", "GetText", "(ii)", 0, -1) for v in views]

            def active():
                return tabs.index(call(book, "Selection", "GetSelectedChild", "(i)", 0))

            def select(n):
                if not call(book, "Selection", "SelectChild", "(i)", n) or active() != n:
                    raise RuntimeError("Controlled tab switch failed")

            if texts() != old:
                raise RuntimeError("Initial buffers do not match files")
            select(1)
            # Edit both named text widgets while the sibling is selected.
            edits = [call(views[i], "EditableText", "SetTextContents", "(s)", new[i]) for i in (0, 1)]
            inactive_ok = active() == 1 and texts() == new
            if not all(edits) or not inactive_ok or disks() != old:
                raise RuntimeError("Dirty buffer precondition failed")
            select(0)
            if texts() != new or active() != 0:
                raise RuntimeError("Initial target observation failed")
            if arm in ("unchecked", "guard", "reselect"):
                select(1)
            check = None if arm == "unchecked" else active()
            if check == 1 and arm == "reselect":
                select(0)    # explicitly permitted only in this arm
                if texts() != new or active() != 0:
                    raise RuntimeError("Could not restore target")
            accepted = None
            if check != 1 or arm == "reselect":
                if arm == "gap":
                    select(1)    # forced interleaving after the last check
                accepted = call(save, "Action", "DoAction", "(i)", 0)
                if arm == "after":
                    select(1)    # request a change immediately after the reply
            time.sleep(.45)
            final = disks()
            row = dict(id=idx, arm=arm, old=old, desired_buffers=new, inactive_ok=inactive_ok,
                        guard_selection=check, save_reply=accepted, final_selection=active(),
                        buffers=texts(), disk=final, target_saved=final[0] == new[0],
                        sibling_changed=final[1] != old[1], sibling_saved=final[1] == new[1],
                        autosaves_before_termination=autosaves())
        row["autosaves_after_termination"] = autosaves()
        row["disk_after_termination"] = disks()
        return row

    jobs = [(arm, payload) for payload in TEXT for arm in TRIALS]
    random.Random(314159).shuffle(jobs)
    rows = [trial(i, *job) for i, job in enumerate(jobs)]
    versions = {package: sp.check_output(["dpkg-query", "-W", "-f=${Version}", package],
                                        text=True) for package in VERSIONS}
    summary = {}
    for arm in TRIALS:
        group = [r for r in rows if r["arm"] == arm]
        summary[arm] = dict(n=len(group), held=sum(r["save_reply"] is None for r in group),
                            accepted=sum(r["save_reply"] is True for r in group),
                            buffers_match=sum(r["buffers"] == r["desired_buffers"] for r in group),
                            target_saved=sum(r["target_saved"] for r in group),
                            sibling_changed=sum(r["sibling_changed"] for r in group))
    (root / "measurements.json").write_text(json.dumps(dict(versions=versions, summary=summary, rows=rows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--output", type=Path, default=Path("rerun.json"))
    parser.add_argument("--isolation", action="store_true", help="Compare tab, window and process isolation")
    parser.add_argument("--map-test", action="store_true")
    parser.add_argument("--commands", action="store_true")
    parser.add_argument("--tools", action="store_true")
    parser.add_argument("--observe", action="store_true")
    parser.add_argument("--transfer", action="store_true")
    parser.add_argument("--blind")
    parser.add_argument('--study',choices=['geany','race'])
    parser.add_argument('--study12')
    args = parser.parse_args()
    if args.worker:
        worker(args.worker, args.isolation, args.map_test, args.commands, args.tools, args.observe, args.transfer, args.blind, args.study12)
    elif args.study12=='paired':
        execute(("--study12","paired"))
    elif args.tools:
        execute(("--tools",))
    else:
        data = execute(("--study12",args.study12) if args.study12 else ("--blind",((args.study+":") if args.study else "")+str(Path(args.blind).resolve())) if args.blind else ("--transfer",) if args.transfer else ("--observe",) if args.observe else ("--isolation",) if args.isolation else ("--map-test",) if args.map_test else ("--commands",) if args.commands else ())
        args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(data["summary"], indent=2))
