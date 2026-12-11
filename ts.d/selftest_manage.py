# ts manage selftest: session/pane/workspace rows and their Ctrl+K entries, Inbox, buffers, typed-input and confirm views.
import core as C
import manage
from selftest_fx import FX, PANE, SESSION, act_args, by_title, eq, fake_run, titles

BOGUS = "zzz"


def t_session_rows_put_the_attached_one_first_and_offer_new():
    sess = FX["ls"] + [{"name": "alpha", "attached": False, "window_count": 2}]
    rows = manage.session_rows(sess, SESSION, "")
    eq(titles(rows), [SESSION, "alpha", "New Session"])
    eq(rows[0]["hint"], "attached")
    eq(act_args(rows[1]["action"]["run"]), ("session-switch", ["alpha"]))
    eq(titles(rows[1]["actions"]), ["Rename", "Set Note", "Detach Clients", "Kill Session"])
    eq(rows[1]["actions"][3]["fill"], "ts :confirm session-kill alpha")
def t_pane_rows_carry_the_full_ctrl_k_set():
    with fake_run():
        rows = manage.pane_rows(SESSION, "")
    focused = rows[0]
    eq(titles(focused["actions"]), ["Rename", "Minimize", "Toggle Zoom", "Pin As Picture-In-Picture", "Unpin Picture-In-Picture",
                                    "Move To Workspace", "Screenshot", "Copy ID", "Close Pane"])
    eq(act_args(focused["action"]["run"])[0], "pane-focus")
def t_a_minimized_pane_offers_restore():
    fx = {"windows": {**FX["windows"], "windows": [{**w, "minimized": True} for w in FX["windows"]["windows"]]}}
    with fake_run(**fx): rows = manage.pane_rows(SESSION, "")
    assert "Restore" in titles(rows[0]["actions"]) and "minimized" in rows[0]["hint"]
def t_workspace_rows_current_first_then_populated_then_empty():
    with fake_run():
        rows = manage.workspace_rows(SESSION, "")
    eq(rows[0]["hint"], "current")
    assert [r["hint"] for r in rows[1:3]] == ["1 panes", "1 panes"], [r["hint"] for r in rows]
    assert rows[-1]["hint"] == "empty"
    assert "Close Workspace" not in titles(rows[-1]["actions"]) and "Close Workspace" in titles(rows[0]["actions"])
def t_inbox_lists_items_defensively_and_always_opens_the_inbox():
    att = {"counts": {"approval": 1, "ask": 0}, "items": [{"summary": "approve go test", "kind": "approval"}, {"kind": "mail"}, "junk"]}
    with fake_run(attention=att): rows = manage.inbox_view("")
    eq(titles(rows), ["approve go test", "Inbox item", "Open Inbox"])
    eq(rows[-1]["subtitle"], "1 approval")
    with fake_run(): eq(titles(manage.inbox_view("")), ["Open Inbox"])
def t_buffers_paste_copy_delete_or_empty_notice():
    with fake_run(buffers={"buffers": ["buffer0001"]}): rows = manage.buffer_rows("")
    eq(act_args(rows[0]["action"]["run"]), ("buffer-paste", ["buffer0001"]))
    eq(titles(rows[0]["actions"]), ["Copy To Clipboard", "Delete Buffer"])
    with fake_run(): eq(titles(manage.buffer_rows("")), ["No paste buffers"])
def t_rename_view_for_session_pane_and_workspace():
    eq(titles(manage.rename_view(f"session {SESSION} ")), ["Type the new name"])
    rows = manage.rename_view(f"session {SESSION} new name")
    eq(act_args(rows[0]["action"]["run"]), ("session-rename", [SESSION, "new name"]))
    eq(act_args(manage.rename_view(f"pane {PANE} build")[0]["action"]["run"]), ("pane-rename", [PANE, "build"]))
    eq(titles(manage.rename_view("ws 2 ")), ["Type the new name", "Clear The Name"])
    eq(act_args(manage.rename_view("ws 2 review")[0]["action"]["run"]), ("ws-rename", ["2", "review"]))
    eq(titles(manage.rename_view("ws 12 x")), ["rename: expected session NAME, pane ID or ws N"])
    eq(titles(manage.rename_view("pane notauuid x")), ["rename: expected session NAME, pane ID or ws N"])
def t_accent_note_new_save_views():
    eq(titles(manage.accent_view("2 ")), ["Type a colour name or #hex", "Clear The Accent"])
    eq(act_args(manage.accent_view("2 green")[0]["action"]["run"]), ("ws-accent", ["2", "green"]))
    eq(titles(manage.accent_view("0 green")), ["accent: expected a workspace 1-9"])
    eq(act_args(manage.note_view(f"{SESSION} next: ship it")[0]["action"]["run"]), ("session-note", [SESSION, "next: ship it"]))
    eq(titles(manage.note_view(f"{SESSION} ")), ["Type the note", "Clear The Note"])
    eq(act_args(manage.new_view("work")[0]["action"]["run"]), ("session-new", ["work"]))
    eq(titles(manage.new_view("")), ["Type a session name"])
    assert manage.new_view("bad name")[0]["subtitle"] == "Enter goes back"
    eq(act_args(manage.save_view("three-up")[0]["action"]["run"]), ("template-save", ["three-up"]))
def t_move_view_lists_nine_workspaces_and_filters():
    rows = manage.move_view(f"{PANE} ")
    eq(len(rows), 9)
    eq(act_args(rows[2]["action"]["run"]), ("pane-move", [PANE, "3"]))
    eq(titles(manage.move_view(f"{PANE} 7")), ["Workspace 7"])
    eq(titles(manage.move_view("nope")), ["move: expected a pane id"])
def t_confirm_view_has_one_confirm_row_and_cancel():
    rows = manage.confirm_view("session-kill alpha")
    eq(titles(rows), ["Confirm: Kill Session alpha", "Cancel"])
    eq(act_args(rows[0]["action"]["run"]), ("session-kill", ["alpha"]))
    eq(titles(manage.confirm_view(f"pane-close {PANE}"))[0], f"Confirm: Close Pane {PANE[:8]}")
    eq(titles(manage.confirm_view("server-kill"))[0], "Confirm: Stop The Daemon")
def t_confirm_view_refuses_unknown_verbs_and_unsafe_arguments():
    eq(titles(manage.confirm_view("palette evil")), ["confirm: unsupported action"])
    eq(titles(manage.confirm_view("session-kill a;b")), ["confirm: unsupported action"])
    eq(titles(manage.confirm_view("session-kill $(id)")), ["confirm: unsupported action"])


def t_every_manage_view_narrows_to_matching_rows():
    sess = FX["ls"] + [{"name": "alpha", "attached": False, "window_count": 2}]
    eq(titles(manage.session_rows(sess, SESSION, "alp")), ["alpha"])
    eq(titles(manage.session_rows(sess, SESSION, "zzz")), [])
    assert "New Session" in titles(manage.session_rows(sess, SESSION, "new"))
    with fake_run():
        eq(titles(manage.pane_rows(SESSION, "ws 2")), ["work"])
        eq(manage.pane_rows(SESSION, "zzz"), [])
        eq(titles(manage.workspace_rows(SESSION, "tool")), ["3: tool"])
        eq(manage.workspace_rows(SESSION, "zzz"), [])
    with fake_run(buffers={"buffers": ["alpha1", "beta2"]}):
        eq(titles(manage.buffer_rows("beta")), ["beta2"])
    att = {"counts": {"ask": 1}, "items": [{"summary": "approve go test", "kind": "approval"}]}
    with fake_run(attention=att):
        eq(titles(manage.inbox_view("approve")), ["approve go test"])
        eq(manage.inbox_view("zzz"), [])
def t_the_focused_pane_leads_the_pane_list():
    wins = [{**w, "focused": w["display_name"] == "tool"} for w in FX["windows"]["windows"]]
    with fake_run(windows={**FX["windows"], "windows": wins}):
        eq(manage.pane_rows(SESSION, "")[0]["title"], "tool")


def t_a_named_empty_workspace_sorts_before_an_unnamed_one():
    spaces = [{"workspace": n, "name": "", "window_count": 0, "current": n == 1} for n in range(1, 10)]
    spaces[6]["name"] = "later"
    with fake_run(workspaces={"workspaces": spaces}): rows = manage.workspace_rows(SESSION, "")
    eq(titles(rows)[:2], ["Workspace 1", "7: later"])
