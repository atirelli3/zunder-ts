# ts verbs: every action that changes something or opens a terminal. `ts --act <verb> <args>` runs here;
# VERBS maps a verb to (function, validator), the validator checks each argument first, tuios gets an argv list (never a shell).
import re
import subprocess
import syslog

import core as C
import data

ACTION_RE = re.compile(r"[A-Za-z0-9_:.-]{1,80}")
PATH_RE = re.compile(r"[a-z0-9_.]{1,120}")
INT_RE = re.compile(r"-?[0-9]{1,9}")
ARRANGE = {"tiled", "even-horizontal", "even-vertical"}
TERM = {  # words after `tuios` -> hold the window open when the command ends
    ("config", "edit"): False, ("config", "browse"): False, ("config", "origin"): True, ("config", "files"): True,
    ("config", "reset"): False, ("doctor", "agents"): True, ("doctor", "shell"): True, ("doctor", "keep-awake"): True,
    ("logs",): True, ("list-clients",): True, ("list-hooks",): True, ("list-dock-components",): True, ("hosts",): True,
    ("keybinds", "list"): True, ("keybinds", "doctor"): True, ("keybinds", "list-custom"): True, ("tutor",): False,
    ("look", "pick"): False, ("look", "export"): True, ("look", "share"): True}


def printable(s, limit=255): return isinstance(s, str) and s.isprintable() and len(s) <= limit
def tuios(*args): return C.run(C.TUIOS, *args, timeout=C.ACTION_TIMEOUT)
def toast_failed(title, done, fallback): C.notify(title, C.first_line(done.err) or C.first_line(done.out) or fallback)
def attached():
    sess, err = data.sessions()
    return None if err else data.current(sess)
def with_client(title, fn):
    cur = attached()
    if cur is None: return C.notify(title, data.NO_CLIENT)
    fn(cur)
def call(title, *args, focus=False):
    done = tuios(*args)
    if done.rc: toast_failed(title, done, f"tuios {args[0]} failed")
    elif focus: C.focus_terminal()
    return done


# ═══ palette actions and tape verbs
def do_palette(name):
    found, err = data.actions()
    if name not in {str(a.get("name")) for a in found or []}: return C.notify("Action Failed", err or f"tuios has no action {name}")
    with_client("Action Failed", lambda cur: call("Action Failed", "run-command", "-s", cur, "Action", name, focus=True))
def do_tape(verb, arg):
    with_client("Action Failed", lambda cur: call("Action Failed", "run-command", "-s", cur, verb, arg, focus=True))
def tape_ok(args): return len(args) == 2 and ((args[0] == "ArrangePanes" and args[1] in ARRANGE) or (args[0] == "SetMasterCount" and args[1] in C.WORKSPACES))
def do_terminal():
    try: C.launch([C.TERMINAL])
    except C.Err as e: C.notify("Terminal Failed", str(e))
def do_term(*words):
    try: C.run_in_terminal(C.TUIOS, *words, hold=TERM.get(words, True))
    except C.Err as e: C.notify("Terminal Failed", str(e))
def term_ok(args):
    a = tuple(args)
    return a in TERM or (len(a) == 3 and a[:2] == ("layout", "export") and bool(C.NAME_RE.fullmatch(a[2])))


# ═══ sessions
def do_session_switch(name):
    cur = attached()
    if cur is None: return launch_tuios("attach", name)
    if name == cur or call("Switch Failed", "switch-session", "-s", cur, name).rc == 0: C.focus_terminal()
def launch_tuios(*args):
    try: C.run_in_terminal(C.TUIOS, *args)
    except C.Err as e: C.notify("Terminal Failed", str(e))
def do_session_new(name):
    cur = attached()
    if cur is None: return launch_tuios("new", name)
    call("Create Failed", "switch-session", "--create", "-s", cur, name, focus=True)
def do_session_rename(old, new): call("Rename Failed", "rename-session", old, new)
def do_session_kill(name): call("Kill Failed", "kill-session", name)
def do_session_detach(name): call("Detach Failed", "detach-client", "-s", name)
def do_session_note(name, text): call("Note Failed", *(("note", "set", "-s", name, "--", text) if text else ("note", "clear", "-s", name)))


# ═══ panes and workspaces
def do_pane_focus(pane_id, workspace):
    def go(cur):
        if call("Focus Failed", "select-workspace", workspace, "-s", cur).rc == 0: call("Focus Failed", "focus-window", "-s", cur, pane_id, focus=True)
    with_client("Focus Failed", go)
def pane_call(title, flags_for):
    return lambda pane_id, *rest: with_client(title, lambda cur: call(title, *flags_for(cur, pane_id, *rest)))
do_pane_rename = pane_call("Rename Failed", lambda cur, i, name: ("set-window", "-s", cur, "-w", i, "--name", name))
do_pane_minimize = pane_call("Minimize Failed", lambda cur, i, mode: ("set-window", "-s", cur, "-w", i, "--minimize" if mode == "on" else "--restore"))
do_pane_zoom = pane_call("Zoom Failed", lambda cur, i: ("zoom-window", "-s", cur, "-w", i))
do_pane_pip = pane_call("Pin Failed", lambda cur, i: ("pip", "-s", cur, "--off") if i == "off" else ("pip", "-s", cur, i))
do_pane_move = pane_call("Move Failed", lambda cur, i, ws: ("move-window", ws, "-s", cur, "-w", i))
do_pane_screenshot = pane_call("Screenshot Failed", lambda cur, i: ("screenshot", "-s", cur, "-w", i))
do_pane_close = pane_call("Close Failed", lambda cur, i: ("close-window", "-s", cur, i))
do_ws_select = lambda n: with_client("Switch Failed", lambda cur: call("Switch Failed", "select-workspace", n, "-s", cur, focus=True))
do_ws_rename = lambda n, name: with_client("Rename Failed", lambda cur: call("Rename Failed", "set-workspace-name", n, "-s", cur, *(["--", name] if name else [])))
do_ws_accent = lambda n, color: with_client("Accent Failed", lambda cur: call("Accent Failed", "set-workspace-accent", n, "-s", cur, *(["--", color] if color else [])))
do_ws_close = lambda n: with_client("Close Failed", lambda cur: call("Close Failed", "close-workspace", n, "-s", cur))
def uuid_ok(i): return bool(C.UUID_RE.fullmatch(i))
def pane_ok(n): return lambda a: len(a) == n and uuid_ok(a[0]) and all(printable(x) for x in a[1:])


# ═══ config, themes, looks, layouts
def option_for(path):
    opts, err = data.options()
    return next((o for o in opts or [] if o.get("path") == path), None), err
def value_error(opt, value):
    if opt["type"] == "bool": return None if value in ("true", "false") else "expected true or false"
    if opt.get("accepted") and value not in opt["accepted"]: return "expected one of " + ", ".join(opt["accepted"])
    if opt["type"] != "int": return None
    if not INT_RE.fullmatch(value): return "expected a whole number"
    lo, hi = opt.get("min"), opt.get("max")
    return f"expected {lo} to {hi}" if lo is not None and hi is not None and not lo <= int(value) <= hi else None
def do_config_set(path, value):
    opt, err = option_for(path)
    if opt is None: return C.notify("Set Failed", err or f"tuios has no option {path}")
    bad = None if value == data.default_text(opt) else value_error(opt, value)
    if bad: return C.notify("Set Failed", f"{path}: {bad}")
    call("Set Failed", "set-config", path, "--", value)
def config_set_ok(a): return len(a) == 2 and bool(PATH_RE.fullmatch(a[0])) and printable(a[1])
def do_config_apply(): call("Apply Failed", "config", "apply")
def do_config_prune(): call("Prune Failed", "config", "prune", "--yes")
def do_theme_set(name):
    found, err = data.themes(name)
    if not found or name not in found["themes"]: return C.notify("Theme Failed", err or f"tuios has no theme {name}")
    call("Theme Failed", "set-config", "theme", name)
def do_theme_reload(): call("Theme Failed", "theme", "reload")
def do_theme_import(path): call("Import Failed", "import-theme", path)
def do_look_apply(source): call("Look Failed", "look", "apply", source, "--yes")
def do_look_remove(): call("Look Failed", "look", "remove", "--yes")
def do_template(kind): return lambda name: with_client("Layout Failed", lambda cur: call("Layout Failed", "layout", kind, name, "-s", cur))
do_template_load, do_template_save = do_template("load"), do_template("save")
def do_template_delete(name): call("Layout Failed", "layout", "delete", name)
def source_ok(a): return len(a) == 1 and bool(a[0]) and printable(a[0]) and not a[0].startswith("-")


# ═══ paste buffers and the daemon
def do_buffer_paste(name): with_client("Paste Failed", lambda cur: call("Paste Failed", "paste-buffer", "-b", name, "-s", cur, focus=True))
def do_buffer_copy(name):
    shown = tuios("show-buffer", "-b", name)
    if shown.rc: return toast_failed("Copy Failed", shown, "could not read the buffer")
    try: subprocess.run(["wl-copy"], input=shown.out, encoding="utf-8", timeout=C.TIMEOUT, check=True)
    except (OSError, subprocess.SubprocessError) as e: C.notify("Copy Failed", f"wl-copy: {e}")
def do_buffer_delete(name): call("Delete Failed", "delete-buffer", "-b", name)
def do_server_restart(): call("Restart Failed", "restart-server", "--yes")
def do_server_kill(): call("Stop Failed", "kill-server")


# ═══ dispatch
def name_ok(n): return lambda a: len(a) == n and all(C.NAME_RE.fullmatch(x) for x in a)
def none_ok(a): return a == []
VERBS = {
    "palette": (do_palette, lambda a: len(a) == 1 and bool(ACTION_RE.fullmatch(a[0]))), "tape": (do_tape, tape_ok),
    "terminal": (do_terminal, none_ok), "term": (do_term, term_ok),
    "session-switch": (do_session_switch, name_ok(1)), "session-new": (do_session_new, name_ok(1)),
    "session-rename": (do_session_rename, name_ok(2)),
    "session-kill": (do_session_kill, name_ok(1)), "session-detach": (do_session_detach, name_ok(1)),
    "session-note": (do_session_note, lambda a: len(a) == 2 and bool(C.NAME_RE.fullmatch(a[0])) and printable(a[1], 200)),
    "pane-focus": (do_pane_focus, lambda a: len(a) == 2 and uuid_ok(a[0]) and a[1] in C.WORKSPACES),
    "pane-rename": (do_pane_rename, lambda a: len(a) == 2 and uuid_ok(a[0]) and printable(a[1], 64)),
    "pane-minimize": (do_pane_minimize, lambda a: len(a) == 2 and uuid_ok(a[0]) and a[1] in ("on", "off")),
    "pane-zoom": (do_pane_zoom, pane_ok(1)), "pane-pip": (do_pane_pip, lambda a: len(a) == 1 and (a[0] == "off" or uuid_ok(a[0]))),
    "pane-move": (do_pane_move, lambda a: len(a) == 2 and uuid_ok(a[0]) and a[1] in C.WORKSPACES),
    "pane-screenshot": (do_pane_screenshot, pane_ok(1)), "pane-close": (do_pane_close, pane_ok(1)),
    "ws-select": (do_ws_select, lambda a: len(a) == 1 and a[0] in C.WORKSPACES),
    "ws-rename": (do_ws_rename, lambda a: len(a) == 2 and a[0] in C.WORKSPACES and printable(a[1], 64)),
    "ws-accent": (do_ws_accent, lambda a: len(a) == 2 and a[0] in C.WORKSPACES and printable(a[1], 32)),
    "ws-close": (do_ws_close, lambda a: len(a) == 1 and a[0] in C.WORKSPACES),
    "config-set": (do_config_set, config_set_ok), "config-apply": (do_config_apply, none_ok), "config-prune": (do_config_prune, none_ok),
    "theme-set": (do_theme_set, name_ok(1)), "theme-reload": (do_theme_reload, none_ok), "theme-import": (do_theme_import, source_ok),
    "look-apply": (do_look_apply, source_ok), "look-remove": (do_look_remove, none_ok),
    "template-load": (do_template_load, name_ok(1)), "template-save": (do_template_save, name_ok(1)), "template-delete": (do_template_delete, name_ok(1)),
    "buffer-paste": (do_buffer_paste, name_ok(1)), "buffer-copy": (do_buffer_copy, name_ok(1)), "buffer-delete": (do_buffer_delete, name_ok(1)),
    "server-restart": (do_server_restart, none_ok), "server-kill": (do_server_kill, none_ok)}
def run(args):
    verb, rest = (args[0], args[1:]) if args else ("", [])
    fn, ok = VERBS.get(verb, (None, None))
    if fn is None or not ok(rest):
        syslog.syslog(f"ts: refused --act {C.text(' '.join(args))[:200]}")
        return C.notify("ts", f"Unknown or invalid action: {C.text(verb)}")
    try: fn(*rest)
    except Exception as e: C.fail("ts Failed", e)
