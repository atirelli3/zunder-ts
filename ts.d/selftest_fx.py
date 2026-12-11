# ts selftest fixture: real `tuios ... --json` output recorded on the X1 (fixture.json), eq/ok/bad asserts, and fake_run()
# which monkeypatches core.run so every test drives the plugin's own logic against scripted results, never a real tuios.
import contextlib, copy, json, os, shlex, subprocess

import core as C

HERE = os.path.dirname(os.path.realpath(__file__))
FX = json.load(open(os.path.join(HERE, "fixture.json")))
SESSION = FX["ls"][0]["name"]
PANE = FX["windows"]["windows"][0]["window_id"]
GHOSTTY = [{"id": "15e78e18e33a09525ec4ad28c71e945b", "app_id": "com.mitchellh.ghostty", "focused": True}]


class FakeRun:
    def __init__(self): self.calls = []
    def __call__(self, *argv, timeout=None):
        self.calls.append(argv)
        return self.script(argv)
    def script(self, argv): return C.Result(0, "", "")
    def tuios_calls(self): return [c[1:] for c in self.calls if c[0] == "tuios"]


def reply(argv, fx):
    key = " ".join(argv[1:])
    if argv[0] == "umbriel": return C.Result(0, json.dumps(fx["umbriel"]), "") if key == "windows --json" else C.Result(0, "", "")
    if argv[0] != "tuios": return C.Result(0, "", "")
    table = {"ls --json": "ls", "actions --json": "actions", "list-options --json": "options", "list-attention --json": "attention",
             "list-buffers --json": "buffers"}
    for prefix, name in (("list-windows", "windows"), ("list-workspaces", "workspaces"), ("list-agents", "agents")):
        if argv[1] == prefix: return C.Result(0, json.dumps(fx[name]), "")
    if key in table: return C.Result(0, json.dumps(fx[table[key]]), "")
    if argv[1] == "list-themes": return themes(argv, fx)
    if key == "layout list --json": return C.Result(0, json.dumps(fx["layouts"]), "")
    if key == "look show": return C.Result(0, "No look is applied.\n", "")
    if key == "look list --json": return C.Result(1, "", "tuios cannot get the look list from the gallery")
    if key == "--version": return C.Result(0, "tuios version 0.13.4-dev\n", "")
    return C.Result(0, "", "")
def themes(argv, fx):
    out = copy.deepcopy(fx["themes"])
    if "--filter" in argv:
        needle = argv[argv.index("--filter") + 1]
        out["themes"] = [t for t in out["themes"] if needle in t]
        out["matched"] = len(out["themes"])
    return C.Result(0, json.dumps(out), "")
def world(**changes):
    fx = copy.deepcopy(FX)
    fx.update(umbriel=copy.deepcopy(GHOSTTY), layouts=[])
    for key, value in changes.items(): fx[key] = value
    return fx
def unattached(): return [{**s, "attached": False} for s in FX["ls"]]


@contextlib.contextmanager
def fake_run(handler=None, **changes):
    fx = world(**changes)
    fk = FakeRun()
    fk.script = handler or (lambda argv: reply(argv, fx))
    keep, keep_notify, keep_launch, keep_term, keep_sub = C.run, C.notify, C.launch, C.run_in_terminal, subprocess.run
    notifications, launched, subs = [], [], []
    subprocess.run = lambda *a, **k: subs.append((a, k))
    C.run, C.notify = fk, lambda title, body="": notifications.append(f"{title}|{body}")
    C.launch = lambda cmd: launched.append(list(cmd))
    C.run_in_terminal = lambda *argv, hold=False: launched.append(["terminal", *argv, "hold" if hold else "quick"])
    fk.notifications, fk.launched, fk.subs = notifications, launched, subs
    try: yield fk
    finally: C.run, C.notify, C.launch, C.run_in_terminal, subprocess.run = keep, keep_notify, keep_launch, keep_term, keep_sub


def eq(a, b, msg=""):
    assert a == b, f"{msg}\n  got:      {a!r}\n  expected: {b!r}" if msg else f"{a!r} != {b!r}"
def titles(rows): return [r["title"] for r in rows]
def by_title(rows, title):
    for r in rows:
        if r["title"] == title: return r
    raise AssertionError(f"no row titled {title!r} in {titles(rows)}")
def act_args(run_string):
    parts = shlex.split(run_string.split(";")[0])
    assert parts[1] == "--act", run_string
    return parts[2], parts[3:]
def all_runs(rows):
    for r in rows:
        for a in [r.get("action", {})] + r.get("actions", []):
            if "run" in a and "--act" in a["run"]: yield a["run"]
