# ts palette: tuios's command palette read live (`tuios actions --json`), one view per category, with the live rows
# (sessions, panes, workspaces, agents) in front, plus the global search and the layout extras the palette lacks.
import re

import core as C
import data
import manage
import ui

COVERED = re.compile(r"workspace_prefix_switch_[1-9]")
ARRANGE = (("Tiled", "tiled"), ("Even Horizontal", "even-horizontal"), ("Even Vertical", "even-vertical"))


def action_row(a, show_category=False):
    name, category = str(a["name"]), data.action_category(a)
    entries = [{"title": "Copy Action Name", "copy": name}]
    return ui.R(a.get("title") or name, "", C.act("palette", name), category if show_category else "", C.glyph_for(name, category), entries)
def layout_extras(rest):
    rows = [ui.R(f"Arrange Panes: {title}", "", C.act("tape", "ArrangePanes", mode), "", C.glyph("layout")) for title, mode in ARRANGE]
    rows += [ui.R(f"Master Panes: {n}", "", C.act("tape", "SetMasterCount", n), "", C.glyph("layout")) for n in "123456789"]
    return [r for r in rows if not rest or ui.words_match(rest, r["title"])]
def agent_rows(cur, rest):
    agents, err = data.agents(cur)
    if err: return [ui.err_row(f"tuios: {err}")]
    rows = []
    for a in agents:
        name = C.text(a.get("name") or a.get("display_name") or a.get("window") or "agent")
        if rest and not ui.words_match(rest, name, a.get("state", "")): continue
        pid = str(a.get("window_id") or a.get("window") or "")
        action = C.act("pane-focus", pid, str(a.get("workspace", 1))) if C.UUID_RE.fullmatch(pid) else C.act("palette", "prefix_inbox")
        rows.append(ui.R(name, "", action, C.text(a.get("state") or a.get("agent_state") or ""), C.glyph("agents")))
    return rows
def live_rows(category, cur, sess, rest):
    if category == "session": return manage.session_rows(sess, cur, rest) if sess is not None else []
    if cur is None: return []
    if category == "window": return manage.pane_rows(cur, rest)
    if category == "navigation": return manage.workspace_rows(cur, rest)
    if category == "agents": return agent_rows(cur, rest)
    if category == "layout": return layout_extras(rest)
    return []
def category_view(category, rest):
    action_list, err = data.actions()
    if err: return [ui.err_row(f"tuios: {err}")]
    (sess, cur), serr = manage.live()
    rows = live_rows(category, cur, sess, rest)
    if cur is None: return ([ui.err_row(f"tuios: {serr}")] if serr else []) + rows + manage.no_client_rows()
    own = [a for a in action_list if data.action_category(a) == category and not COVERED.fullmatch(str(a.get("name", "")))]
    return rows + [action_row(a) for a in own if not rest or ui.words_match(rest, a.get("title", ""), a.get("name", ""), a.get("description", ""))]
def search(query, command_rows):
    action_list, err = data.actions()
    (_, cur), _ = manage.live()
    matches = [action_row(a, True) for a in action_list or [] if ui.words_match(query, a.get("title", ""), a.get("name", ""), data.action_category(a))]
    rows = [r for r in command_rows if ui.words_match(query, r["title"], r["hint"])] + (matches[:40] if cur is not None else [])
    if cur is None and matches: rows += manage.no_client_rows()
    return rows
