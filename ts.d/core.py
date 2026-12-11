# ts core: paths, glyphs, running programs, hostile-text cleaning, notifications, the reopen/verb command strings,
# the terminal launcher, and the Umbriel focus helper.
import collections, json, os, re, shlex, shutil, subprocess, sys, syslog, traceback, unicodedata

SELF = os.path.realpath(sys.argv[0])
ZUNDER = shutil.which("zunder") or "zunder"
TUIOS, UMBRIEL, TERMINAL = "tuios", "umbriel", "ghostty"
TIMEOUT, ACTION_TIMEOUT = 8, 30
NO_CHARS = {"Cc", "Cf", "Zl", "Zp", "Cs", "Co", "Cn"}
GLYPHS = {name: chr(code) for name, code in dict(
    tuios=0xF018D, window=0xF05B0, layout=0xF056E, grid=0xF0570, session=0xF0379, agents=0xF06A9, view=0xF0208,
    run=0xF040A, paste=0xF0192, copy=0xF018F, keyboard=0xF030C, folder=0xF024B, user=0xF0241, cog=0xF0493,
    palette=0xF03D8, camera=0xF0100, split=0xF0577, plus=0xF0415, close=0xF0156, trash=0xF01B4, pencil=0xF03EB,
    search=0xF0349, inbox=0xF0687, bell=0xF009A, reload=0xF0450, power=0xF0425, pin=0xF0403, note=0xF039C,
    list=0xF0279, server=0xF048B, tune=0xF062E, swap=0xF04E1, help=0xF02D7, info=0xF02FC, fullscreen=0xF0293,
    check=0xF012C, cancel=0xF073A, export=0xF0207, import_=0xF02FA, share=0xF0497, history=0xF02DA, stop=0xF04DB,
    tab=0xF04EE, key=0xF0306, rotate=0xF0467, text=0xF021A, layers=0xF0328).items()}
ACTION_GLYPHS = (
    ("screenshot", "camera"), ("split", "split"), ("paste", "paste"), ("copy", "copy"), ("theme", "palette"),
    ("look", "palette"), ("setting", "cog"), ("rename", "pencil"), ("close", "close"), ("new_", "plus"),
    ("zoom", "fullscreen"), ("fullscreen", "fullscreen"), ("workspace", "grid"), ("master", "layout"),
    ("layout", "layout"), ("scroll", "layout"), ("tiling", "layout"), ("search", "search"), ("agent", "agents"),
    ("inbox", "inbox"), ("mail", "inbox"), ("note", "note"), ("pip", "pin"), ("float", "pin"), ("keybind", "keyboard"),
    ("help", "help"), ("log", "list"), ("reload", "reload"), ("restart", "reload"), ("daemon", "server"),
    ("host", "server"), ("machine", "server"), ("session", "session"), ("task", "list"), ("tape", "run"),
    ("hint", "search"), ("window", "window"), ("minimize", "window"), ("restore", "window"))
CATEGORY_GLYPHS = {"window": "window", "layout": "layout", "navigation": "grid", "session": "session", "agents": "agents",
                   "view": "view", "run": "run", "clipboard": "paste", "keybind": "keyboard", "files": "folder", "user": "user"}

NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:@+-]{0,63}")
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
WORKSPACES = tuple(str(n) for n in range(1, 10))

class Err(Exception): pass
Result = collections.namedtuple("Result", "rc out err")


# ═══ running programs
def run(*argv, timeout=TIMEOUT):
    try:
        done = subprocess.run(argv, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout, env={**os.environ, "LC_ALL": "C.UTF-8"})
    except OSError: return Result(-1, "", f"{argv[0]} is not available")
    except subprocess.TimeoutExpired: return Result(-1, "", f"{argv[0]} timed out")
    return Result(done.returncode, done.stdout, done.stderr)
def first_line(text): return next((l.strip() for l in text.splitlines() if l.strip()), "")
def text(s): return "".join(" " if unicodedata.category(c) in NO_CHARS else c for c in str(s)).strip()
def glyph(name): return GLYPHS[name]
def glyph_for(action_name, category):
    key = action_name.lower()
    name = next((g for frag, g in ACTION_GLYPHS if frag in key), CATEGORY_GLYPHS.get(category.lower(), "tuios"))
    return GLYPHS[name]


# ═══ notifications and the command strings a row runs
def notify(title, body=""):
    esc = lambda s: text(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if run("notify-send", "-a", "tuios", "--", esc(title), esc(body)).rc:
        print(f"{text(title)}: {text(body)}", file=sys.stderr)
        syslog.syslog(f"ts: {text(title)}: {text(body)}"[:500])
def fail(title, exc):
    syslog.syslog(text(traceback.format_exc())[:2000])
    notify(title, f"{type(exc).__name__}: {first_line(str(exc)) or str(exc)}")
def reopen(query): return f"; {shlex.quote(ZUNDER)} show {shlex.quote(query)}"
def me(*args): return " ".join([shlex.quote(SELF)] + [shlex.quote(a) for a in args])
def act(verb, *args, then=None): return {"run": me("--act", verb, *args) + (reopen(then) if then is not None else "")}
def act_entry(title, glyph_name, verb, *args, then=None): return {"title": title, "glyph": glyph(glyph_name), **act(verb, *args, then=then)}
def fill_entry(title, glyph_name, query): return {"title": title, "glyph": glyph(glyph_name), "fill": query}


# ═══ terminals: a plain ghostty window, and Umbriel focus
def launch(cmd):
    try: p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError as e: raise Err(f"cannot start {cmd[0]}: {e.strerror}")
    try: rc = p.wait(timeout=0.6)
    except subprocess.TimeoutExpired: return
    if rc: raise Err(f"{cmd[0]} exited with status {rc}")
def run_in_terminal(*argv, hold=False):
    cmd_str = " ".join(shlex.quote(a) for a in argv)
    prompt = 'printf "\\n(exit %s) Press Enter to close. " "$?"; read -r _'
    launch([TERMINAL, "-e", "sh", "-c", f"{cmd_str}; {prompt}" if hold else f"{cmd_str} || {{ {prompt}; }}"])
def terminal_windows():
    done = run(UMBRIEL, "windows", "--json")
    try: wins = json.loads(done.out) if done.rc == 0 else []
    except ValueError: return []
    return [w for w in wins if isinstance(w, dict) and "ghostty" in str(w.get("app_id", "")).lower()]
def focus_terminal():
    terms = terminal_windows()
    if not terms or any(w.get("focused") for w in terms): return
    done = run(UMBRIEL, "msg", "window-focus", str(terms[0]["id"]))
    if done.rc: notify("Focus Failed", first_line(done.err) or f"umbriel exited {done.rc}")
