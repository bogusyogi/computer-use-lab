import ctypes as ct
import json
import os
from contextlib import ExitStack
import random
import re
import subprocess as sp
import time


def prop(window, attr):
    obj = ["-root"] if window == 0 else ["-id", hex(window)]
    return sp.check_output(["xprop", *obj, attr], text=True).strip()


def xids(window, attr):
    return [int(s, 16) for s in re.findall(r"0x[\da-fA-F]+", prop(window, attr))]


class Focus:
    """Read keyboard focus and observe focus events on the private X server."""
    def __init__(self):
        self.lib = lib = ct.CDLL("libX11.so.6")
        display, xid, mask = ct.c_void_p, ct.c_ulong, ct.c_long
        lib.XOpenDisplay.argtypes = [ct.c_char_p]
        lib.XOpenDisplay.restype = display
        lib.XGetInputFocus.argtypes = [display, ct.POINTER(xid), ct.POINTER(ct.c_int)]
        lib.XSelectInput.argtypes = [display, xid, mask]
        lib.XSync.argtypes = [display, ct.c_int]
        lib.XCheckWindowEvent.argtypes = [display, xid, mask, ct.c_void_p]
        lib.XCloseDisplay.argtypes = [display]
        self.display = lib.XOpenDisplay(None)
        if not self.display:
            raise RuntimeError("Private X server unavailable")
        self.mask = 1 << 21    # FocusChangeMask

    def current(self):
        w, revert = ct.c_ulong(), ct.c_int()
        self.lib.XGetInputFocus(self.display, ct.byref(w), ct.byref(revert))
        return w.value

    def watch(self, window):
        self.lib.XSelectInput(self.display, window, self.mask)
        self.lib.XSync(self.display, 0)

    def events(self, window):
        self.lib.XSync(self.display, 0)
        e = (ct.c_long * 24)()   # XEvent
        events = []
        while self.lib.XCheckWindowEvent(self.display, window, self.mask, ct.byref(e)):
            code = ct.cast(e, ct.POINTER(ct.c_int))[0]
            events.append({9: "in", 10: "out"}.get(code, code))
        return events

    def close(self):
        self.lib.XCloseDisplay(self.display)


def measure(root, child, apps, tree, role, name, children, call, texts, versions):
    focus = Focus()

    def wait_for(test, description):
        for _ in range(100):
            v = test()
            if v:
                return v
            time.sleep(.04)
        raise RuntimeError(description)

    def clients():
        return [w for w in xids(0, "_NET_CLIENT_LIST") if w]

    def current():
        wins = xids(0, "_NET_ACTIVE_WINDOW")
        active = wins[0] if wins else None
        key = focus.current()
        descendants = []
        if active:
            tree = sp.check_output(["xwininfo", "-id", hex(active), "-tree"], text=True)
            descendants = [int(s, 16) for s in re.findall(r"(?m)^\s+(0x[\da-fA-F]+)\s", tree)]
        return {"active": active, "keyboard": key, "keyboard_in_active": key in [active, *descendants]}

    def trial(pair, arm, payload):
        folder = root / f"{pair}-{arm}"
        folder.mkdir()
        paths = [folder / n for n in ("first.txt", "second.txt")]
        old = [f"first {pair}\n", f"second {pair}\n"]
        new = [f"{payload} {pair}\n", f"draft {pair}\n"]
        for p, t in zip(paths, old):
            p.write_text(t)

        def disk():
            return [p.read_bytes().decode("utf-8") for p in paths]

        with ExitStack() as stack:
            groups = [[0], [1]] if arm == "processes" else [[0, 1]]
            wins = [None, None]
            views = [None, None]
            saves = [None, None]
            books = [None, None]
            pids = [None, None]
            for i, group in enumerate(groups):
                home = folder / f"home{i}"
                home.mkdir()
                mode = "tab" if arm == "tabs" else "window"
                launch = ["mousepad", "--disable-server", f"--opening-mode={mode}",
                          *(paths[j] for j in group)]
                p = stack.enter_context(child(launch, env=dict(os.environ, HOME=str(home))))
                count = 1 if arm == "tabs" else len(group)

                def discover():
                    if p.poll() is not None:
                        raise RuntimeError("Private launch failed")
                    frames = [f for app in apps(p.pid) for f in children(app) if role(f) == "frame"]
                    if len(frames) != count:
                        return
                    found = []
                    windows = [w for w in clients()
                               if prop(w, "_NET_WM_PID").endswith("= " + str(p.pid))]
                    if len(windows) != count:
                        return
                    for frame in frames:
                        nodes = list(tree(frame))
                        entries = [x for x in nodes if role(x) == "text"]
                        buttons = [x for x in nodes if role(x) == "button" and name(x) == "Save"]
                        tablists = [x for x in nodes if role(x) == "page tab list"]
                        if len(buttons) != 1 or len(tablists) != 1 or not entries:
                            return
                        for entry in entries:
                            value = read(entry)
                            if value not in old:
                                return
                            j = old.index(value)
                            possible = [w for w in windows if arm == "tabs" or
                                        paths[j].name in prop(w, "_NET_WM_NAME")]
                            if len(possible) != 1:
                                return
                            found.append((j, entry, buttons[0], tablists[0], possible[0]))
                    if sorted(item[0] for item in found) == group:
                        return found

                def read(view):
                    return call(view, "Text", "GetText", "(ii)", 0, -1)

                for j, v, button, book, window in wait_for(discover, "Could not identify documents"):
                    wins[j], views[j], saves[j], books[j], pids[j] = window, v, button, book, p.pid

            if (len(set(wins)) != (1 if arm == "tabs" else 2)
                    or len(set(pids)) != len(groups)):
                raise RuntimeError("Topology mismatch")
            for w in set(wins):
                focus.watch(w)

            def activate(j):
                if arm == "tabs" and not call(books[j], "Selection", "SelectChild", "(i)", j):
                    raise RuntimeError("Tab selection failed")
                if not call(views[j], "Component", "GrabFocus"):
                    raise RuntimeError("Could not request focus")
                def ready():
                    state = current()
                    selected = call(books[j], "Selection", "GetSelectedChild", "(i)", 0)
                    correct = (selected == children(books[j])[j if arm == "tabs" else 0])
                    if correct and state["active"] == wins[j] and state["keyboard_in_active"]:
                        return state
                return wait_for(ready, f"Focus not confirmed for {wins[j]} (observed {current()})")

            activate(1)
            for view, content in zip(views, new):
                if not call(view, "EditableText", "SetTextContents", "(s)", content):
                    raise RuntimeError("Staging failed")
            before = activate(0)
            if [read(v) for v in views] != new or disk() != old:
                raise RuntimeError("Staging verification failed")
            # Controlled switch after target verification. Observe but never retarget the Save.
            switched = activate(1)
            switch_events = [focus.events(w) for w in dict.fromkeys(wins)]
            reply = call(saves[0], "Action", "DoAction", "(i)", 0)
            instant = current()
            time.sleep(.45)
            final = current()
            changes = [focus.events(w) for w in dict.fromkeys(wins)]
            actual = disk()
            row = dict(pair=pair, arm=arm, pids=pids, windows=wins,
                       old=old, desired_buffers=new, buffers=[read(v) for v in views],
                       before=before, switched=switched, after_reply=instant, final=final,
                       focus_events_while_setting_up=switch_events, focus_events_during_save=changes,
                       save_reply=reply, disk=actual, target_saved=actual[0] == new[0],
                       sibling_changed=actual[1] != old[1])
        row["disk_after_termination"] = disk()
        return row

    arms = ["tabs", "windows", "processes"]
    jobs = [(i, arm, payload) for i, payload in enumerate(texts) for arm in arms]
    random.Random(314159).shuffle(jobs)
    with child(["xfwm4", "--compositor=off", "--sm-client-disable"]):
        wait_for(lambda: xids(0, "_NET_SUPPORTING_WM_CHECK"), "No private window manager")
        rows = [trial(*job) for job in jobs]
    focus.close()
    summary = {}
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        summary[arm] = dict(n=len(group), accepted=sum(r["save_reply"] is True for r in group),
                            target_saved=sum(r["target_saved"] for r in group),
                            sibling_changed=sum(r["sibling_changed"] for r in group),
                            window_focus_events_during_save=sum(any(r["focus_events_during_save"]) for r in group),
                            sibling_window_active_after=sum(r["final"]["active"] == r["windows"][1] and
                                                         r["windows"][0] != r["windows"][1] for r in group))
    packages = {pkg: sp.check_output(["dpkg-query", "-W", "-f=${Version}", pkg], text=True)
                for pkg in (*versions, "xfwm4", "libx11-6", "x11-utils")}
    (root / "measurements.json").write_text(json.dumps(dict(versions=packages, summary=summary, rows=rows)))
