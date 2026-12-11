# ts palette selftest: category views (live rows first), the global search, the layout extras, no-client behaviour.
import core as C
import manage
import palette
import router
from selftest_fx import FX, PANE, SESSION, act_args, by_title, eq, fake_run, titles, unattached


def t_every_real_palette_action_appears_in_its_category_view():
    cats = {}
    for a in FX["actions"]["actions"]: cats.setdefault(a["category"].lower(), []).append(a)
    with fake_run():
        for cat, acts in cats.items():
            shown = titles(palette.category_view(cat, ""))
            for a in acts:
                if a["name"].startswith("workspace_prefix_switch_"): continue
                assert a["title"] in shown, f"{cat}: {a['title']} is missing"
def t_an_action_row_runs_the_palette_verb_with_its_name():
    with fake_run():
        row = by_title(palette.category_view("layout", ""), "Toggle tiling")
    eq(act_args(row["action"]["run"]), ("palette", ["toggle_tiling"]))
    eq(row["actions"][0], {"title": "Copy Action Name", "copy": "toggle_tiling"})
def t_window_view_leads_with_the_live_panes():
    with fake_run():
        rows = palette.category_view("window", "")
    first = rows[0]
    eq(act_args(first["action"]["run"])[0], "pane-focus")
    assert first["hint"].startswith("ws "), first
    assert "New window" in titles(rows)
def t_navigation_view_leads_with_workspaces_and_hides_the_nine_switch_duplicates():
    with fake_run():
        rows = palette.category_view("navigation", "")
    assert titles(rows)[0].startswith("1: home"), titles(rows)[:3]
    assert not [t for t in titles(rows) if t.startswith("Workspace ") and t[10:].isdigit() and act_args(by_title(rows, t)["action"]["run"])[0] == "palette"]
    assert "Next workspace" in titles(rows)
def t_layout_view_adds_arrange_and_master_count():
    with fake_run():
        rows = palette.category_view("layout", "")
    eq(act_args(by_title(rows, "Arrange Panes: Even Vertical")["action"]["run"]), ("tape", ["ArrangePanes", "even-vertical"]))
    eq(act_args(by_title(rows, "Master Panes: 3")["action"]["run"]), ("tape", ["SetMasterCount", "3"]))
    assert "Toggle tiling" in titles(rows)
def t_session_view_leads_with_sessions_then_the_session_actions():
    with fake_run():
        rows = palette.category_view("session", "")
    eq(rows[0]["title"], SESSION)
    assert "New Session" in titles(rows) and "Settings" in titles(rows)
def t_filter_matches_title_name_and_description_words():
    with fake_run():
        eq(titles(palette.category_view("layout", "equalize")), ["Equalize splits"])
        eq(titles(palette.category_view("layout", "zzzz")), [])
def t_agents_rows_use_the_pane_or_fall_back_to_the_inbox():
    live = [{"name": "claude", "state": "working", "window_id": PANE, "workspace": 2}, {"name": "codex", "state": "idle"}]
    with fake_run(agents={"agents": live}):
        rows = palette.category_view("agents", "")
    eq(act_args(by_title(rows, "claude")["action"]["run"]), ("pane-focus", [PANE, "2"]))
    eq(act_args(by_title(rows, "codex")["action"]["run"]), ("palette", ["prefix_inbox"]))
    eq(by_title(rows, "claude")["hint"], "working")
def t_without_a_client_palette_rows_become_a_notice_and_an_open_terminal_row():
    with fake_run(ls=unattached()):
        rows = palette.category_view("layout", "")
    eq(titles(rows), ["No tuios client attached", "Open Terminal"])
    eq(act_args(rows[1]["action"]["run"]), ("terminal", []))
def t_sessions_stay_listed_without_a_client():
    with fake_run(ls=unattached()):
        rows = palette.category_view("session", "")
    eq(rows[0]["title"], SESSION)
    assert titles(rows)[-1] == "Open Terminal"
def t_user_actions_get_their_own_category():
    extra = {"actions": FX["actions"]["actions"] + [{"name": "user:deploy", "title": "Deploy", "category": "Run", "description": "d"}]}
    with fake_run(actions=extra):
        eq(titles(palette.category_view("user", "")), ["Deploy"])
        assert "user" in router.dynamic_categories()
def t_search_finds_actions_by_title_and_labels_their_category():
    with fake_run():
        rows = palette.search("split", router.command_rows())
    row = by_title(rows, "Split vertical")
    eq(row["hint"], "layout")
    assert len([r for r in rows if r["hint"] in ("layout", "window")]) <= 40
def t_search_offers_commands_too():
    with fake_run():
        assert "Layout" in titles(palette.search("lay", router.command_rows()))


def t_filters_narrow_the_live_rows_too():
    with fake_run():
        eq(titles(palette.layout_extras("Master Panes: 3")), ["Master Panes: 3"])
        eq(palette.layout_extras("zzz"), [])
        eq(palette.agent_rows(SESSION, "zzz"), [])
    with fake_run(agents={"agents": [{"name": "claude", "state": "working"}, {"name": "codex", "state": "idle"}]}):
        eq(titles(palette.agent_rows(SESSION, "idle")), ["codex"])
        eq(titles(palette.agent_rows(SESSION, "claude")), ["claude"])
def t_search_without_a_client_shows_the_notice_only_when_something_matched():
    with fake_run(ls=unattached()):
        assert "No tuios client attached" in titles(palette.search("split", router.command_rows()))
        eq(palette.search("zzzzqq", router.command_rows()), [])
def t_action_rows_label_their_category_only_in_search():
    a = FX["actions"]["actions"][0]
    eq(palette.action_row(a)["hint"], "")
    eq(palette.action_row(a, True)["hint"], a["category"].lower())
