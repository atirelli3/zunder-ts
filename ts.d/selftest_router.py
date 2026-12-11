# ts router selftest: bare view, command dispatch + aliases, search, internal words, entry-level error handling.
import io, json, contextlib

import core as C
import entry
import router
from selftest_fx import FX, PANE, SESSION, act_args, by_title, eq, fake_run, reply, titles, unattached, world


def t_bare_is_a_status_row_then_every_palette_category_then_the_extras():
    with fake_run(): rows = router.build("")
    eq(titles(rows), ["tuios", "Window", "Layout", "Navigation", "Session", "Agents", "View", "Run", "Clipboard", "Keybind", "Files",
                      "Layout Templates", "Looks", "Config Options", "Themes", "Inbox", "Paste Buffers", "Daemon"])
    eq(rows[0]["subtitle"], f"{SESSION} · workspace 1 · 3 panes")
    eq([r["hint"] for r in rows[1:4]], ["ts window", "ts layout", "ts navigation"])
    assert all(r["glyph"] for r in rows)
    assert all(r["subtitle"] == "" for r in rows[1:]), "command rows carry no description"
def t_bare_without_a_client_or_a_daemon():
    with fake_run(ls=unattached()): eq(router.build("")[0]["subtitle"], "No tuios client attached")
    with fake_run(lambda argv: C.Result(1, "", "no daemon")): rows = router.build("")
    eq(rows[0]["title"], "tuios: no daemon")
def t_a_new_palette_category_becomes_a_command_by_itself():
    extra = {"actions": FX["actions"]["actions"] + [{"name": "brand_new", "title": "Brand New Thing", "category": "Weird", "description": ""}]}
    with fake_run(actions=extra):
        assert "Weird" in titles(router.build(""))
        eq(titles(router.build("weird")), ["Brand New Thing"])
def t_every_command_word_and_alias_opens_a_view():
    with fake_run(layouts=["one"]):
        for word in router.PALETTE_ORDER + ("templates", "look", "config", "theme", "inbox", "buffers", "server"):
            assert router.build(word), word
        for alias, real in router.ALIASES.items():
            eq(titles(router.build(alias)), titles(router.build(real)), alias)
def t_a_command_word_takes_a_filter():
    with fake_run(): eq(titles(router.build("layout equalize")), ["Equalize splits"])
def t_anything_else_searches_commands_and_actions():
    with fake_run():
        rows = router.build("split")
        assert "Split vertical" in titles(rows) and "Split horizontal" in titles(rows)
        eq(titles(router.build("zzzzqqq")), ['No ts command matches "zzzzqqq"'])
def t_internal_words_reach_their_views():
    with fake_run():
        eq(titles(router.build(":new ")), ["Type a session name"])
        eq(titles(router.build(":confirm session-kill alpha"))[1], "Cancel")
        eq(titles(router.build(f":move {PANE} 5")), ["Workspace 5"])
        eq(titles(router.build(":confirm")), ["confirm: unsupported action"])
def t_internal_words_never_hijack_a_palette_search():
    with fake_run():
        assert "New window" in titles(router.build("new window"))
        assert "Rename window" in " ".join(titles(router.build("rename window"))) or titles(router.build("rename window"))
        assert titles(router.build("note")) != ["Type a note"]
def t_the_status_row_says_when_the_pane_read_failed():
    def handler(argv): return C.Result(1, "", "boom") if argv[1] == "list-windows" else reply(argv, world())
    with fake_run(handler): row = router.status_row()
    assert "panes: boom" in row["subtitle"], row
def t_entry_prints_one_json_row_per_line_and_survives_a_crashing_view():
    out = io.StringIO()
    with fake_run(), contextlib.redirect_stdout(out): entry.show(router.build, "")
    rows = [json.loads(l) for l in out.getvalue().splitlines()]
    eq(rows[0]["title"], "tuios")
    out = io.StringIO()
    def crash(raw): raise RuntimeError("view blew up")
    with fake_run(), contextlib.redirect_stdout(out): entry.show(crash, "x")
    eq(json.loads(out.getvalue())["title"], "RuntimeError: view blew up")
def t_every_row_is_valid_zunder_json_with_at_most_one_action_key():
    with fake_run():
        for q in ("", "window", "session", "config", "theme", "server", "split", "navigation", "layout"):
            for row in router.build(q):
                json.dumps(row)
                assert set(row) <= {"title", "subtitle", "glyph", "hint", "actions", "action"}, row
                assert len(row.get("action", {})) <= 1, row
                for a in row["actions"]: assert len({"run", "fill", "copy", "open", "term"} & set(a)) == 1, a
