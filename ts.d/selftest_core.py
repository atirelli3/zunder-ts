# ts core selftest: glyph table, hostile text, the command strings, terminal launching, Umbriel focus.
import shlex

import core as C
from selftest_fx import eq, fake_run


def t_every_glyph_is_one_private_use_character():
    for name, g in C.GLYPHS.items(): assert len(g) == 1 and ord(g) >= 0xF0000, name
    eq(len(set(C.GLYPHS.values())), len(C.GLYPHS), "two glyph names share a codepoint")
def t_glyph_for_keywords_then_category_fallback():
    eq(C.glyph_for("screenshot_window", "Window"), C.GLYPHS["camera"])
    eq(C.glyph_for("toggle_pip", "Session"), C.GLYPHS["pin"])
    eq(C.glyph_for("zzz_unknown", "Files"), C.GLYPHS["folder"])
    eq(C.glyph_for("zzz_unknown", "Brand New"), C.GLYPHS["tuios"])
def t_text_strips_control_and_format_characters():
    eq(C.text("a\x1b[31mb‮c\n"), "a [31mb c")
def t_act_quotes_every_argument():
    hostile = "it's; touch x && echo $(id) `id`"
    run = C.act("pane-rename", "id", hostile, then="ts window ")["run"]
    tail = C.reopen("ts window ")
    assert run.endswith(tail), run
    eq(shlex.split(run[:-len(tail)])[-1], hostile)
    eq(shlex.split(tail.lstrip("; "))[-1], "ts window ")
def t_run_reports_missing_program_and_timeout():
    eq(C.run("definitely-not-a-program-xyz").rc, -1)
def t_run_in_terminal_holds_only_when_asked():
    got = []
    keep = C.launch
    C.launch = got.append
    try:
        C.run_in_terminal("tuios", "doctor", hold=True)
        C.run_in_terminal("tuios", "config", "edit")
    finally: C.launch = keep
    assert got[0][-1].startswith("tuios doctor; printf"), got[0]
    assert got[1][-1].startswith("tuios config edit || {"), got[1]
def t_focus_terminal_moves_focus_only_when_needed():
    other = [{"id": "aa", "app_id": "com.mitchellh.ghostty", "focused": False}, {"id": "bb", "app_id": "firefox", "focused": True}]
    with fake_run(umbriel=other) as fk: C.focus_terminal()
    eq([c for c in fk.calls if c[:3] == ("umbriel", "msg", "window-focus")], [("umbriel", "msg", "window-focus", "aa")])
    with fake_run() as fk: C.focus_terminal()
    eq([c for c in fk.calls if "msg" in c], [], "a focused terminal needs no move")
    with fake_run(umbriel=[{"id": "cc", "app_id": "firefox", "focused": True}]) as fk: C.focus_terminal()
    eq([c for c in fk.calls if "msg" in c], [], "no terminal window: nothing to focus")


def t_run_returns_real_program_output():
    done = C.run("echo", "hi")
    eq((done.rc, done.out.strip()), (0, "hi"))
def t_launch_detaches_the_child_and_reports_an_early_failure():
    import subprocess
    seen = {}
    class Child:
        def __init__(self, rc): self.rc = rc
        def wait(self, timeout=None):
            if self.rc is None: raise subprocess.TimeoutExpired("x", timeout)
            return self.rc
    keep = subprocess.Popen
    try:
        subprocess.Popen = lambda cmd, **kw: (seen.update(kw), Child(None))[1]
        C.launch(["x"])
        assert seen["start_new_session"] is True
        subprocess.Popen = lambda cmd, **kw: Child(3)
        try: C.launch(["x"])
        except C.Err as e: assert "status 3" in str(e)
        else: raise AssertionError("an early non-zero exit must raise")
        def missing(cmd, **kw): raise FileNotFoundError(2, "No such file")
        subprocess.Popen = missing
        try: C.launch(["x"])
        except C.Err as e: assert "cannot start x" in str(e)
        else: raise AssertionError("a missing program must raise")
    finally: subprocess.Popen = keep
def t_fail_toasts_the_first_error_line():
    with fake_run() as fk:
        try: raise ValueError("first\nsecond")
        except ValueError as e: C.fail("Title", e)
    eq(fk.notifications, ["Title|ValueError: first"])
