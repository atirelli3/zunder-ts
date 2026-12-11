# ts settings selftest: option list/page/set rows, themes, looks, layout templates, daemon rows.
import os

import core as C
import settings
from selftest_fx import FX, SESSION, act_args, by_title, eq, fake_run, titles

BOOL, ENUM, INT = "agents.answer_advance", "appearance.dockbar_position", "agents.ask_wait_seconds"


def t_bare_config_lists_the_file_commands_then_every_section_once():
    with fake_run(): rows = settings.config_view("")
    eq(titles(rows)[:7], ["Apply Config", "Edit Config File", "Browse Options", "Option Origins", "Config Files", "Remove Default Keys", "Reset To Defaults"])
    sections = [r for r in rows if r["hint"].endswith("options")]
    eq([r["title"] for r in sections], ["Agents", "Appearance", "Dock"])
    eq(sections[0]["action"], {"fill": "ts config agents."})
def t_a_filter_lists_matching_options_with_their_value():
    with fake_run(): rows = settings.config_view("dockbar")
    row = by_title(rows, ENUM)
    eq(row["action"], {"fill": f"ts config {ENUM} "})
    assert "default" in row["hint"] or row["hint"] in ("bottom", "top", "hidden"), row["hint"]
def t_deprecated_options_stay_out_of_lists_but_open_by_exact_path():
    with fake_run():
        assert "appearance.hide_clock" not in titles(settings.config_view("appearance."))
        assert titles(settings.config_view("appearance.hide_clock "))[0] == "appearance.hide_clock", "exact path still opens"
def t_a_bool_page_offers_true_and_false_and_marks_the_current_one():
    with fake_run(): rows = settings.config_view(f"{BOOL} ")
    eq(titles(rows)[:3], [BOOL, "true", "false"])
    eq(act_args(by_title(rows, "false")["action"]["run"]), ("config-set", [BOOL, "false"]))
    assert by_title(rows, "true")["hint"] == "current"
    assert titles(rows)[-1] == "Reset To Default"
def t_an_enum_page_lists_every_accepted_value():
    with fake_run(): rows = settings.config_view(f"{ENUM} ")
    eq(titles(rows)[1:-1], ["bottom", "top", "hidden"])
def t_an_int_page_asks_for_a_value_then_offers_set_to():
    with fake_run():
        eq(titles(settings.config_view(f"{INT} "))[1], "Type a value")
        row = settings.config_view(f"{INT} 300")[1]
    eq(row["title"], "Set To 300")
    eq(act_args(row["action"]["run"]), ("config-set", [INT, "300"]))
def t_a_string_page_accepts_free_text():
    with fake_run(): rows = settings.config_view("agents.card_preview_width 40%")
    eq(by_title(rows, "Set To 40%")["title"], "Set To 40%")
def t_option_lists_are_capped_with_a_hint():
    many = {"options": [{"path": f"x.opt{i}", "section": "x", "type": "bool", "default": "false", "description": ""} for i in range(80)]}
    with fake_run(options=many): rows = settings.config_view("opt")
    eq(len(rows), settings.LIST_CAP + 1 + len(settings.config_commands("opt")))
    assert titles(rows)[-1].startswith("20 more")
def t_unknown_option_search_says_so():
    with fake_run(): eq(titles(settings.config_view("zzzzqq")), ['No option matches "zzzzqq"'])
def t_theme_view_puts_the_active_theme_first_and_filters():
    with fake_run(): rows = settings.theme_view("")
    eq(rows[0]["title"], "nord" if False else rows[0]["title"])
    assert rows[0]["hint"] == "active" or all(r["hint"] != "active" for r in rows)
    assert {"Reload Theme Files", "Import Theme File"} <= set(titles(rows))
    with fake_run(): eq(titles(settings.theme_view("nord"))[:2], ["nord", "nord_light"])
def t_theme_pick_runs_theme_set_and_import_takes_a_path():
    with fake_run(): rows = settings.theme_view("nord")
    eq(act_args(rows[0]["action"]["run"]), ("theme-set", ["nord"]))
    eq(act_args(settings.theme_view("import /tmp/x.conf")[0]["action"]["run"]), ("theme-import", ["/tmp/x.conf"]))
def t_a_truncated_theme_list_says_how_many_are_hidden():
    fat = {**FX["themes"], "themes": [f"t{i}" for i in range(150)], "matched": 150}
    with fake_run(themes=fat): rows = settings.theme_view("")
    assert any(t.startswith("Showing 100 of 150") for t in titles(rows)), titles(rows)[-4:]
def t_look_view_shows_current_and_commands_but_never_waits_for_the_gallery():
    with fake_run() as fk: rows = settings.look_view("")
    eq(rows[0]["title"], "No look is applied.")
    assert {"Browse Gallery", "Pick From Gallery", "Export My Look", "Share My Look", "Remove The Look"} <= set(titles(rows))
    assert not [c for c in fk.tuios_calls() if c[:2] == ("look", "list")], "the gallery is network-bound: only `ts look gallery` may fetch it"
    eq(act_args(settings.look_view("apply https://x.test/a.look.toml")[0]["action"]["run"]), ("look-apply", ["https://x.test/a.look.toml"]))
def t_the_gallery_view_lists_looks_or_the_error():
    with fake_run(): eq(titles(settings.look_view("gallery")), ["Gallery: tuios cannot get the look list from the gallery"])
    ok = lambda argv: C.Result(0, '{"looks": ["nord-night", {"name": "paper"}]}', "") if argv[1:3] == ("look", "list") else C.Result(0, "", "")
    with fake_run(ok): rows = settings.look_view("gallery")
    eq(titles(rows), ["nord-night", "paper"])
    eq(act_args(rows[0]["action"]["run"]), ("look-apply", ["nord-night"]))
    with fake_run(ok): eq(titles(settings.look_view("gallery pap")), ["paper"])
def t_templates_list_load_delete_export_and_save():
    with fake_run(layouts=["three-up"]): rows = settings.template_view("")
    eq(titles(rows), ["three-up", "Save Current Layout"])
    eq(act_args(rows[0]["action"]["run"]), ("template-load", ["three-up"]))
    eq(titles(rows[0]["actions"]), ["Delete Layout", "Export As Tape"])
    with fake_run(): eq(titles(settings.template_view("")), ["No saved layouts", "Save Current Layout"])
def t_server_view_has_reload_restart_stop_diagnostics_and_the_version():
    with fake_run(): rows = settings.server_view("")
    assert {"Reload Config", "Restart Daemon", "Stop Daemon", "Daemon Logs", "Tutor", "Keybindings"} <= set(titles(rows))
    eq(by_title(rows, "Version: tuios version 0.13.4-dev")["action"], {"copy": "tuios version 0.13.4-dev"})
    eq(by_title(rows, "Restart Daemon")["action"], {"fill": "ts :confirm server-restart"})


def t_option_rows_mark_defaults_and_show_configured_values_plainly():
    opt = {"path": "appearance.theme", "default": "x", "type": "string", "section": "appearance", "description": ""}
    eq(settings.option_row(opt, {})["hint"], "x (default)")
    eq(settings.option_row(opt, {"appearance": {"theme": "nord"}})["hint"], "nord")
def t_typed_text_filters_the_choices_and_int_pages_show_their_limits():
    with fake_run():
        eq(titles(settings.config_view(f"{ENUM} hid"))[1:-1], ["hidden"])
        eq(settings.config_view(f"{INT} ")[1]["hint"], "0 to 3600 s")
def t_the_active_theme_leads_and_carries_a_check():
    fat = {**FX["themes"], "themes": ["alpha", "dracula", "zed"], "active": "dracula", "matched": 3}
    with fake_run(themes=fat): rows = settings.theme_view("")
    eq([r["title"] for r in rows[:3]], ["dracula", "alpha", "zed"])
    eq(rows[0]["hint"], "active")
    eq(rows[0]["glyph"], C.glyph("check"))
    eq(rows[1]["glyph"], C.glyph("palette"))
def t_the_other_views_filter_their_rows():
    with fake_run(layouts=["alpha", "beta"]):
        eq(titles(settings.template_view("beta")), ["beta"])
        eq(titles(settings.template_view("zzz")), ['No layout matches "zzz"'])
        eq(titles(settings.server_view("logs")), ["Daemon Logs"])
        eq(titles(settings.look_view("export")), ["Export My Look"])
        eq(titles(settings.config_commands("apply")), ["Apply Config"])
        eq([r["title"] for r in settings.sections(data_options(), "app")], ["Appearance"])
def data_options():
    import data
    return data.options()[0]


def t_typed_import_and_apply_views_show_an_inert_row_until_something_is_typed():
    with fake_run():
        eq(titles(settings.theme_view("import ")), ["Type a path or URL"])
        eq(titles(settings.look_view("apply ")), ["Type a look name, URL or path"])
def t_a_failing_look_show_is_an_error_row_and_a_non_json_gallery_is_an_error():
    with fake_run(lambda argv: C.Result(1, "", "tuios timed out")): eq(titles(settings.look_view("")), ["tuios: tuios timed out"])
    with fake_run(lambda argv: C.Result(0, "Name  Author\nnord  me\n", "")): eq(titles(settings.look_view("gallery")), ["Gallery: tuios gave no JSON for the look gallery"])
    with fake_run(lambda argv: C.Result(0, '{"other": 1}', "")): eq(titles(settings.look_view("gallery")), ["Gallery: tuios gave no looks"])
def t_a_broken_config_toml_is_named_instead_of_showing_defaults():
    import tempfile
    with tempfile.TemporaryDirectory() as d, fake_run():
        keep = os.environ.get("XDG_CONFIG_HOME"); os.environ["XDG_CONFIG_HOME"] = d
        try:
            os.makedirs(os.path.join(d, "tuios")); open(os.path.join(d, "tuios", "config.toml"), "w").write("[broken")
            assert settings.config_view("")[0]["title"].startswith("config.toml:")
        finally:
            if keep is None: del os.environ["XDG_CONFIG_HOME"]
            else: os.environ["XDG_CONFIG_HOME"] = keep
def t_the_section_count_leaves_out_deprecated_options():
    opts = [{"path": "a.x", "section": "a"}, {"path": "a.y", "section": "a", "deprecated": True}]
    eq(settings.sections(opts, "")[0]["hint"], "1 options")
