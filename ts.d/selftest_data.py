# ts data selftest: session choice, palette grouping, option values from config.toml with defaults.
import os, tempfile

import core as C
import data
from selftest_fx import FX, SESSION, eq, fake_run


def t_current_picks_the_attached_session_seen_last():
    eq(data.current([{"name": "a", "attached": True, "last_active": 1}, {"name": "b", "attached": True, "last_active": 9}, {"name": "c"}]), "b")
    eq(data.current([{"name": "a", "attached": False}]), None)
def t_actions_group_by_category_and_user_actions_split_off():
    groups = data.by_category(FX["actions"]["actions"] + [{"name": "user:deploy", "title": "Deploy", "category": "Run"}])
    assert "window" in groups and "layout" in groups and "navigation" in groups
    eq([a["name"] for a in groups["user"]], ["user:deploy"])
def t_option_value_reads_nested_config_then_defaults():
    opt = {"path": "appearance.theme", "default": "x"}
    eq(data.option_value(opt, {"appearance": {"theme": "noctalia"}}), ("noctalia", "config"))
    eq(data.option_value(opt, {}), ("x", "default"))
    eq(data.option_value({"path": "a.b.c", "default": True}, {"a": {"b": {"c": False}}}), ("false", "config"))
    eq(data.option_value({"path": "a.b", "default": ""}, {}), ("(none)", "default"))
def t_config_tree_survives_a_missing_or_broken_file():
    with tempfile.TemporaryDirectory() as d:
        keep = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = d
        try:
            eq(data.config_tree(), ({}, ""))
            os.makedirs(os.path.join(d, "tuios"))
            open(os.path.join(d, "tuios", "config.toml"), "w").write("[appearance]\ntheme = \"nord\"\n")
            eq(data.config_tree(), ({"appearance": {"theme": "nord"}}, ""))
            open(os.path.join(d, "tuios", "config.toml"), "w").write("[broken")
            tree, err = data.config_tree()
            eq(tree, {})
            assert err.startswith("config.toml:"), err
        finally:
            if keep is None: del os.environ["XDG_CONFIG_HOME"]
            else: os.environ["XDG_CONFIG_HOME"] = keep
def t_readers_turn_failures_into_errors():
    with fake_run(lambda argv: C.Result(1, "", "daemon is down\nmore")):
        eq(data.sessions(), (None, "daemon is down"))
        eq(data.actions(), (None, "daemon is down"))
    with fake_run(lambda argv: C.Result(0, "not json", "")):
        eq(data.sessions(), (None, "tuios returned invalid JSON"))
def t_layouts_buffers_and_looks_accept_strings_and_dicts():
    eq(data.named(["a", {"name": "b"}, {"id": "c"}, {}, 5]), ["a", "b", "c"])
    with fake_run(layouts=["one", {"name": "two"}]): eq(data.layouts(), (["one", "two"], ""))
    with fake_run(): eq(data.look_gallery()[0], None)
def t_panes_workspaces_and_agents_are_scoped_to_the_session():
    with fake_run() as fk:
        assert data.panes(SESSION)[0]
        assert data.workspaces(SESSION)[0]
        eq(data.agents(SESSION), ([], ""))
    assert all("-s" in c and SESSION in c for c in fk.tuios_calls())


def t_wrongly_shaped_answers_become_named_errors():
    bad = lambda argv: C.Result(0, "[1]" if argv[1] in ("list-attention", "list-themes") else '{"x": 1}', "")
    with fake_run(bad):
        eq(data.attention(), (None, "tuios gave no inbox"))
        eq(data.themes()[1], "tuios gave no themes")
        eq(data.layouts(), (None, "tuios gave no layouts"))
        eq(data.panes(SESSION), (None, "tuios gave no windows"))
    with fake_run(lambda argv: C.Result(1, "", "")): eq(data.look_current(), (None, "tuios exited 1"))
    with fake_run(): eq(data.look_current(), ("No look is applied.", ""))
