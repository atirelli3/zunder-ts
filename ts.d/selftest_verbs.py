# ts verbs selftest: validators refuse hostile input, every verb runs the exact tuios argv, every row the views emit
# resolves to a registered verb whose validator accepts its arguments.
import core as C
import manage
import palette
import router
import settings
import verbs
from selftest_fx import FX, PANE, SESSION, act_args, all_runs, eq, fake_run, reply, unattached, world

HOSTILE = ("$(id)", "a;b", "a b", "`id`", "-x", "", "a\nb", "../x", "a|b")


def calls(fk): return [c for c in fk.tuios_calls() if c[0] not in ("ls", "actions", "list-options", "list-themes")]
def t_unknown_verbs_and_bad_arity_are_refused_with_a_toast():
    with fake_run() as fk:
        verbs.run(["nope"])
        verbs.run(["session-kill"])
        verbs.run([])
    eq(len(fk.notifications), 3)
    eq(calls(fk), [])
def t_name_verbs_refuse_hostile_names():
    for verb in ("session-kill", "session-new", "session-switch", "template-load", "template-delete", "buffer-paste", "theme-set"):
        for bad in HOSTILE:
            with fake_run() as fk: verbs.run([verb, bad])
            eq(calls(fk), [], f"{verb} {bad!r}")
def t_id_and_workspace_verbs_refuse_bad_ids():
    for args in (["pane-close", "x"], ["pane-focus", PANE, "10"], ["pane-move", PANE, "0"], ["ws-select", "a"], ["pane-minimize", PANE, "maybe"]):
        with fake_run() as fk: verbs.run(args)
        eq(calls(fk), [], str(args))
def t_palette_runs_in_the_attached_client_then_focuses_the_terminal():
    with fake_run(umbriel=[{"id": "aa", "app_id": "com.mitchellh.ghostty", "focused": False}]) as fk:
        verbs.run(["palette", "toggle_tiling"])
    eq(calls(fk), [("run-command", "-s", SESSION, "Action", "toggle_tiling")])
    assert ("umbriel", "msg", "window-focus", "aa") in fk.calls
def t_palette_refuses_an_action_tuios_does_not_list():
    with fake_run() as fk: verbs.run(["palette", "format_disk"])
    eq(calls(fk), [])
    assert "no action format_disk" in fk.notifications[0]
def t_palette_without_a_client_toasts_instead_of_running():
    with fake_run(ls=unattached()) as fk: verbs.run(["palette", "toggle_tiling"])
    eq(calls(fk), [])
    eq(fk.notifications, ["Action Failed|No tuios client attached"])
def t_tape_accepts_only_the_two_known_forms():
    with fake_run() as fk:
        verbs.run(["tape", "ArrangePanes", "tiled"]); verbs.run(["tape", "SetMasterCount", "4"])
        verbs.run(["tape", "ArrangePanes", "spiral"]); verbs.run(["tape", "SetMasterCount", "10"]); verbs.run(["tape", "Run", "x"])
    eq(calls(fk), [("run-command", "-s", SESSION, "ArrangePanes", "tiled"), ("run-command", "-s", SESSION, "SetMasterCount", "4")])
def t_session_verbs_run_the_exact_tuios_commands():
    with fake_run() as fk:
        verbs.run(["session-rename", "old", "new"]); verbs.run(["session-kill", "old"]); verbs.run(["session-detach", "old"])
        verbs.run(["session-note", "old", "hi there"]); verbs.run(["session-note", "old", ""])
    eq(calls(fk), [("rename-session", "old", "new"), ("kill-session", "old"), ("detach-client", "-s", "old"),
                   ("note", "set", "-s", "old", "--", "hi there"), ("note", "clear", "-s", "old")])
def t_switching_sessions_uses_the_attached_client_or_opens_a_terminal():
    with fake_run() as fk: verbs.run(["session-switch", "other"])
    eq(calls(fk), [("switch-session", "-s", SESSION, "other")])
    with fake_run() as fk: verbs.run(["session-switch", SESSION])
    eq(calls(fk), [], "already showing it: only focus")
    with fake_run(ls=unattached()) as fk: verbs.run(["session-switch", "other"])
    eq(fk.launched, [["terminal", "tuios", "attach", "other", "quick"]])
def t_new_session_creates_through_the_client_or_a_terminal():
    with fake_run() as fk: verbs.run(["session-new", "work"])
    eq(calls(fk), [("switch-session", "--create", "-s", SESSION, "work")])
    with fake_run(ls=unattached()) as fk: verbs.run(["session-new", "work"])
    eq(fk.launched, [["terminal", "tuios", "new", "work", "quick"]])
def t_pane_verbs_run_the_exact_tuios_commands():
    with fake_run() as fk:
        for args in (["pane-rename", PANE, "build"], ["pane-minimize", PANE, "on"], ["pane-minimize", PANE, "off"], ["pane-zoom", PANE],
                     ["pane-pip", PANE], ["pane-pip", "off"], ["pane-move", PANE, "3"], ["pane-screenshot", PANE], ["pane-close", PANE]):
            verbs.run(args)
    eq(calls(fk), [("set-window", "-s", SESSION, "-w", PANE, "--name", "build"), ("set-window", "-s", SESSION, "-w", PANE, "--minimize"),
                   ("set-window", "-s", SESSION, "-w", PANE, "--restore"), ("zoom-window", "-s", SESSION, "-w", PANE), ("pip", "-s", SESSION, PANE),
                   ("pip", "-s", SESSION, "--off"), ("move-window", "3", "-s", SESSION, "-w", PANE),
                   ("screenshot", "-s", SESSION, "-w", PANE), ("close-window", "-s", SESSION, PANE)])
def t_focusing_a_pane_selects_its_workspace_first_and_stops_if_that_fails():
    with fake_run() as fk: verbs.run(["pane-focus", PANE, "2"])
    eq(calls(fk), [("select-workspace", "2", "-s", SESSION), ("focus-window", "-s", SESSION, PANE)])
    with fake_run(lambda argv: C.Result(1, "", "no such workspace") if argv[1:2] == ("select-workspace",) else C.Result(0, "[]", "")) as fk:
        verbs.run(["pane-focus", PANE, "2"])
    assert not [c for c in fk.tuios_calls() if c[0] == "focus-window"]
def t_workspace_verbs_omit_an_empty_name_or_colour():
    with fake_run() as fk:
        verbs.run(["ws-rename", "2", "review"]); verbs.run(["ws-rename", "2", ""]); verbs.run(["ws-accent", "2", "green"])
        verbs.run(["ws-accent", "2", ""]); verbs.run(["ws-close", "2"]); verbs.run(["ws-select", "3"])
    eq(calls(fk), [("set-workspace-name", "2", "-s", SESSION, "--", "review"), ("set-workspace-name", "2", "-s", SESSION),
                   ("set-workspace-accent", "2", "-s", SESSION, "--", "green"), ("set-workspace-accent", "2", "-s", SESSION),
                   ("close-workspace", "2", "-s", SESSION), ("select-workspace", "3", "-s", SESSION)])
def t_config_set_checks_type_range_and_accepted_values_before_tuios():
    with fake_run() as fk:
        verbs.run(["config-set", "agents.answer_advance", "false"])
        verbs.run(["config-set", "agents.answer_advance", "maybe"])
        verbs.run(["config-set", "agents.ask_wait_seconds", "300"])
        verbs.run(["config-set", "agents.ask_wait_seconds", "99999"])
        verbs.run(["config-set", "agents.ask_wait_seconds", "x"])
        verbs.run(["config-set", "appearance.dockbar_position", "top"])
        verbs.run(["config-set", "appearance.dockbar_position", "left"])
        verbs.run(["config-set", "not.an.option", "1"])
        verbs.run(["config-set", "Bad Path", "1"])
    eq(calls(fk), [("set-config", "agents.answer_advance", "--", "false"), ("set-config", "agents.ask_wait_seconds", "--", "300"),
                   ("set-config", "appearance.dockbar_position", "--", "top")])
    eq(len(fk.notifications), 6)
def t_config_theme_look_layout_buffer_and_daemon_verbs():
    with fake_run(layouts=[]) as fk:
        for args in (["config-apply"], ["config-prune"], ["theme-reload"], ["theme-import", "/tmp/a.conf"], ["look-apply", "tuios.dev/r/x"], ["look-remove"],
                     ["template-load", "one"], ["template-save", "one"], ["template-delete", "one"], ["buffer-paste", "b1"], ["buffer-delete", "b1"],
                     ["server-restart"], ["server-kill"], ["theme-set", "nord"]):
            verbs.run(args)
    eq(calls(fk), [("config", "apply"), ("config", "prune", "--yes"), ("theme", "reload"), ("import-theme", "/tmp/a.conf"),
                   ("look", "apply", "tuios.dev/r/x", "--yes"), ("look", "remove", "--yes"), ("layout", "load", "one", "-s", SESSION),
                   ("layout", "save", "one", "-s", SESSION), ("layout", "delete", "one"), ("paste-buffer", "-b", "b1", "-s", SESSION),
                   ("delete-buffer", "-b", "b1"), ("restart-server", "--yes"), ("kill-server",), ("set-config", "theme", "nord")])
def t_a_theme_tuios_does_not_list_is_refused():
    with fake_run() as fk: verbs.run(["theme-set", "nosuchtheme"])
    assert not [c for c in fk.tuios_calls() if c[0] == "set-config"]
def t_source_verbs_refuse_option_looking_arguments():
    for verb in ("look-apply", "theme-import"):
        with fake_run() as fk: verbs.run([verb, "--take-over"])
        eq(calls(fk), [], verb)
def t_terminal_verb_is_an_allowlist_not_a_shell():
    with fake_run() as fk:
        verbs.run(["term", "doctor", "agents"]); verbs.run(["term", "layout", "export", "one"]); verbs.run(["term", "kill-server"]); verbs.run(["term", "layout", "export", "a;b"])
        verbs.run(["term", "config", "edit"]); verbs.run(["terminal"])
    eq(fk.launched, [["terminal", "tuios", "doctor", "agents", "hold"], ["terminal", "tuios", "layout", "export", "one", "hold"],
                     ["terminal", "tuios", "config", "edit", "quick"], [C.TERMINAL]])
def t_a_failing_tuios_command_toasts_its_first_error_line():
    with fake_run(lambda argv: C.Result(1, "", "boom happened\nstack")) as fk: verbs.run(["server-kill"])
    eq(fk.notifications, ["Stop Failed|boom happened"])
def t_an_exception_inside_a_verb_becomes_a_toast_not_a_crash():
    with fake_run(lambda argv: (_ for _ in ()).throw(RuntimeError("kaboom"))) as fk: verbs.run(["server-kill"])
    assert fk.notifications and "kaboom" in fk.notifications[0]
def t_buffer_copy_reads_the_buffer_and_survives_a_missing_wl_copy():
    import subprocess
    def boom(*a, **k): raise FileNotFoundError("wl-copy")
    with fake_run(lambda argv: C.Result(0, "text", "")) as fk:
        subprocess.run = boom
        verbs.run(["buffer-copy", "b1"])
    assert fk.notifications and fk.notifications[0].startswith("Copy Failed|wl-copy")
SAMPLE = {  # verb -> (valid args, kind of each argument)
    "palette": (["toggle_tiling"], ["action"]), "tape": (["ArrangePanes", "tiled"], ["tape", "tape"]), "terminal": ([], []),
    "term": (["doctor", "agents"], ["term", "term"]), "session-switch": (["a"], ["name"]), "session-new": (["a"], ["name"]),
    "session-rename": (["a", "b"], ["name", "name"]), "session-kill": (["a"], ["name"]), "session-detach": (["a"], ["name"]),
    "session-note": (["a", "hi"], ["name", "text"]), "pane-focus": ([PANE, "2"], ["uuid", "ws"]), "pane-rename": ([PANE, "x"], ["uuid", "text"]),
    "pane-minimize": ([PANE, "on"], ["uuid", "onoff"]), "pane-zoom": ([PANE], ["uuid"]), "pane-pip": ([PANE], ["uuid"]),
    "pane-move": ([PANE, "2"], ["uuid", "ws"]), "pane-screenshot": ([PANE], ["uuid"]), "pane-close": ([PANE], ["uuid"]),
    "ws-select": (["2"], ["ws"]), "ws-rename": (["2", "x"], ["ws", "text"]), "ws-accent": (["2", "x"], ["ws", "text"]), "ws-close": (["2"], ["ws"]),
    "config-set": (["a.b", "1"], ["path", "text"]), "config-apply": ([], []), "config-prune": ([], []), "theme-set": (["a"], ["name"]),
    "theme-reload": ([], []), "theme-import": (["/tmp/a"], ["source"]), "look-apply": (["a"], ["source"]), "look-remove": ([], []),
    "template-load": (["a"], ["name"]), "template-save": (["a"], ["name"]), "template-delete": (["a"], ["name"]), "buffer-paste": (["a"], ["name"]),
    "buffer-copy": (["a"], ["name"]), "buffer-delete": (["a"], ["name"]), "server-restart": ([], []), "server-kill": ([], [])}
BAD = {"name": HOSTILE, "uuid": ("x", "", PANE + "x", "$(id)"), "ws": ("0", "10", "a", "", "1 2"), "text": ("a\nb", "x" * 300, "a\x1bb"),
       "onoff": ("maybe", ""), "action": ("a b", "$(id)", "", "x;y"), "tape": ("Run", "spiral", "", "$(id)"), "term": ("kill-server", "", "x"),
       "path": ("Bad Path", "", "a;b", "A.B"), "source": ("-x", "a\nb", "", "x" * 300)}
def t_every_verb_has_a_sample_and_accepts_it():
    eq(sorted(SAMPLE), sorted(verbs.VERBS))
    for verb, (args, _) in SAMPLE.items(): assert verbs.VERBS[verb][1](args), f"{verb} refuses its own valid sample"
def t_every_validator_refuses_bad_values_in_every_position_and_wrong_arity():
    for verb, (args, kinds) in SAMPLE.items():
        check = verbs.VERBS[verb][1]
        assert not check(args + ["extra"]), f"{verb} accepts an extra argument"
        if args: assert not check(args[:-1]), f"{verb} accepts a missing argument"
        for i, kind in enumerate(kinds):
            for bad in BAD[kind]:
                assert not check(args[:i] + [bad] + args[i + 1:]), f"{verb} accepts {bad!r} as its {kind} argument"
def t_which_terminal_commands_hold_the_window_open_is_pinned():
    eq(sorted(k for k, hold in verbs.TERM.items() if not hold), [("config", "browse"), ("config", "edit"), ("config", "reset"), ("look", "pick"), ("tutor",)])
def t_only_verbs_that_leave_the_screen_to_the_terminal_focus_it():
    other = [{"id": "aa", "app_id": "com.mitchellh.ghostty", "focused": False}]
    focus = {"palette": ["toggle_tiling"], "tape": ["ArrangePanes", "tiled"], "pane-focus": [PANE, "2"], "ws-select": ["2"], "session-new": ["w"],
             "buffer-paste": ["b"], "session-switch": ["other"]}
    for verb, args in SAMPLE.items():
        with fake_run(umbriel=other) as fk: verbs.run([verb] + (focus.get(verb) or args[0]))
        moved = ("umbriel", "msg", "window-focus", "aa") in fk.calls
        eq(moved, verb in focus, f"{verb} focus")
def t_every_row_every_view_emits_resolves_to_a_verb_that_accepts_its_arguments():
    seen = set()
    confirms = [manage.confirm_view(f"{verb} {arg}".strip()) for verb, arg in (
        ("session-kill", "a"), ("ws-close", "2"), ("pane-close", PANE), ("config-prune", ""), ("server-restart", ""), ("server-kill", ""),
        ("look-remove", ""), ("template-delete", "one"))]
    with fake_run(layouts=["one"], buffers={"buffers": ["b1"]}, ls=unattached(),
                  attention={"counts": {"ask": 1}, "items": [{"summary": "x", "kind": "ask"}]}, agents={"agents": [{"name": "c", "window_id": PANE}]}):
        views = [manage.no_client_rows()]
    with fake_run(layouts=["one"], buffers={"buffers": ["b1"]},
                  attention={"counts": {"ask": 1}, "items": [{"summary": "x", "kind": "ask"}]}, agents={"agents": [{"name": "c", "window_id": PANE}]}):
        views += [router.bare(), settings.server_view(""), settings.config_view(""), settings.config_view("dockbar"), settings.config_view("agents.answer_advance "),
                  settings.config_view("appearance.dockbar_position "), settings.config_view("agents.ask_wait_seconds 5"), settings.theme_view(""),
                  settings.theme_view("import /tmp/x.conf"), settings.look_view(""), settings.look_view("apply tuios.dev/r/x"), settings.template_view(""),
                  manage.inbox_view(""), manage.buffer_rows(""), manage.pane_rows(SESSION, ""), manage.workspace_rows(SESSION, ""),
                  manage.session_rows(FX["ls"] + [{"name": "other", "window_count": 1}], SESSION, ""), manage.move_view(f"{PANE} "),
                  manage.rename_view(f"pane {PANE} x"), manage.rename_view("ws 1 x"), manage.rename_view("session main y"),
                  manage.accent_view("1 red"), manage.note_view(f"{SESSION} t"), manage.new_view("w"), manage.save_view("w")] + confirms
        views += [palette.category_view(c, "") for c in router.PALETTE_ORDER]
        for rows in views:
            for run in all_runs(rows):
                verb, args = act_args(run)
                assert verb in verbs.VERBS, f"unregistered verb {verb}"
                assert verbs.VERBS[verb][1](args), f"validator refuses {verb} {args}"
                seen.add(verb)
    eq(sorted(set(verbs.VERBS) - seen), [], "verbs that no view reaches")


def t_config_set_range_and_length_limits_are_inclusive():
    with fake_run() as fk:
        for value in ("0", "3600", "3601", "-1"): verbs.run(["config-set", "agents.ask_wait_seconds", value])
    eq(calls(fk), [("set-config", "agents.ask_wait_seconds", "--", "0"), ("set-config", "agents.ask_wait_seconds", "--", "3600")])
    assert verbs.VERBS["config-set"][1](["a.b", "x" * 255]) and not verbs.VERBS["config-set"][1](["a.b", "x" * 256])
def t_buffer_copy_pipes_the_text_to_wl_copy_and_stops_when_the_buffer_cannot_be_read():
    with fake_run(lambda argv: C.Result(0, "the text", "")) as fk: verbs.run(["buffer-copy", "b1"])
    eq(len(fk.subs), 1)
    eq((fk.subs[0][0][0], fk.subs[0][1]["input"], fk.subs[0][1]["check"]), (["wl-copy"], "the text", True))
    with fake_run(lambda argv: C.Result(1, "", "no such buffer")) as fk2: verbs.run(["buffer-copy", "b1"])
    eq((fk2.subs, fk2.notifications), ([], ["Copy Failed|no such buffer"]))
def t_a_refused_action_toast_names_the_verb():
    with fake_run() as fk: verbs.run(["nope"])
    eq(fk.notifications, ["ts|Unknown or invalid action: nope"])


def t_the_master_count_tape_takes_one_digit_only():
    ok = verbs.VERBS["tape"][1]
    assert ok(["SetMasterCount", "9"]) and ok(["ArrangePanes", "tiled"])
    for bad in ("", "12", "0", "123456789", "a"): assert not ok(["SetMasterCount", bad]), bad
def t_text_that_looks_like_a_flag_reaches_tuios_as_text():
    with fake_run() as fk:
        verbs.run(["session-note", "old", "--help"]); verbs.run(["ws-rename", "2", "-x"]); verbs.run(["config-set", "agents.ask_wait_seconds", "-1"])
    eq(calls(fk)[:2], [("note", "set", "-s", "old", "--", "--help"), ("set-workspace-name", "2", "-s", SESSION, "--", "-x")])
def t_reset_to_default_passes_even_when_the_default_is_outside_the_range():
    opts = [{"path": "agents.acp_version", "type": "int", "default": 0, "min": 1, "max": 2, "section": "agents"},
            {"path": "view.flag", "type": "bool", "default": True, "section": "view"}]
    with fake_run(options={"options": opts}) as fk:
        verbs.run(["config-set", "agents.acp_version", "0"]); verbs.run(["config-set", "view.flag", "true"]); verbs.run(["config-set", "agents.acp_version", "3"])
    eq(calls(fk), [("set-config", "agents.acp_version", "--", "0"), ("set-config", "view.flag", "--", "true")])
    eq(fk.notifications, ["Set Failed|agents.acp_version: expected 1 to 2"])
def t_a_tuios_outage_is_reported_as_the_outage_not_as_a_missing_name():
    down = lambda argv: C.Result(-1, "", "tuios timed out")
    with fake_run(down) as fk:
        verbs.run(["palette", "toggle_calm"]); verbs.run(["config-set", "a.b", "1"]); verbs.run(["theme-set", "nord"])
    eq(fk.notifications, ["Action Failed|tuios timed out", "Set Failed|tuios timed out", "Theme Failed|tuios timed out"])
def t_a_failed_session_switch_does_not_raise_the_terminal():
    fail = lambda argv: C.Result(1, "", "no such session") if argv[1] == "switch-session" else reply(argv, world())
    with fake_run(fail, umbriel=[{"id": "aa", "app_id": "com.mitchellh.ghostty", "focused": False}]) as fk: verbs.run(["session-switch", "other"])
    assert ("umbriel", "msg", "window-focus", "aa") not in fk.calls
    eq(fk.notifications, ["Switch Failed|no such session"])
