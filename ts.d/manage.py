# ts manage: sessions, panes, workspaces, the Inbox, paste buffers, and the typed-input views
# (`ts :rename|move|accent|note|new|save|confirm ...`) that the Ctrl+K entries open.
import core as C
import data
import ui

INERT = {}
TOKEN = C.NAME_RE
CONFIRM = {
    "session-kill": "Kill Session {}", "ws-close": "Close Workspace {}", "pane-close": "Close Pane {}",
    "config-prune": "Remove Default Keys From Config",
    "server-restart": "Restart The Daemon", "server-kill": "Stop The Daemon", "look-remove": "Remove The Look",
    "template-delete": "Delete Layout {}"}


def live():
    sess, err = data.sessions()
    return (sess, data.current(sess) if sess is not None else None), err
def no_client_rows():
    return [ui.R(data.NO_CLIENT, "", INERT, "", C.glyph("info")),
            ui.R("Open Terminal", "", C.act("terminal"), "", C.glyph("tuios"))]
def short(pane_id): return pane_id[:8]


# ═══ sessions
def session_rows(sess, cur, rest):
    rows = []
    for s in sorted(sess, key=lambda s: (s["name"] != cur, s["name"])):
        name = s["name"]
        if rest and not ui.words_match(rest, name): continue
        entries = [C.fill_entry("Rename", "pencil", f"ts :rename session {name} "), C.fill_entry("Set Note", "note", f"ts :note {name} "),
                   C.act_entry("Detach Clients", "swap", "session-detach", name, then="ts session "),
                   C.fill_entry("Kill Session", "trash", f"ts :confirm session-kill {name}")]
        hint = "attached" if name == cur else f"{s.get('window_count', 0)} panes"
        rows.append(ui.R(name, "", C.act("session-switch", name), hint, C.glyph("session"), entries))
    if not rest or ui.words_match(rest, "new session"): rows.append(ui.R("New Session", "", {"fill": "ts :new "}, "ts :new", C.glyph("plus")))
    return rows


# ═══ panes and workspaces
def pane_rows(cur, rest):
    panes, err = data.panes(cur)
    if err: return [ui.err_row(f"tuios: {err}")]
    rows = []
    for w in sorted(panes, key=lambda w: (not w.get("focused"), w.get("workspace", 0))):
        pid, name, ws = str(w.get("window_id", "")), w.get("display_name") or w.get("title") or "pane", w.get("workspace", 0)
        if not C.UUID_RE.fullmatch(pid) or (rest and not ui.words_match(rest, name, f"ws {ws}")): continue
        entries = [C.fill_entry("Rename", "pencil", f"ts :rename pane {pid} "),
                   C.act_entry("Restore" if w.get("minimized") else "Minimize", "window", "pane-minimize", pid, "off" if w.get("minimized") else "on", then="ts window "),
                   C.act_entry("Toggle Zoom", "fullscreen", "pane-zoom", pid), C.act_entry("Pin As Picture-In-Picture", "pin", "pane-pip", pid),
                   C.act_entry("Unpin Picture-In-Picture", "pin", "pane-pip", "off"), C.fill_entry("Move To Workspace", "grid", f"ts :move {pid} "),
                   C.act_entry("Screenshot", "camera", "pane-screenshot", pid), {"title": "Copy ID", "copy": pid},
                   C.fill_entry("Close Pane", "trash", f"ts :confirm pane-close {pid}")]
        rows.append(ui.R(name, "", C.act("pane-focus", pid, str(ws)), f"ws {ws}" + (" · minimized" if w.get("minimized") else ""), C.glyph("window"), entries))
    return rows
def workspace_rows(cur, rest):
    spaces, err = data.workspaces(cur)
    if err: return [ui.err_row(f"tuios: {err}")]
    rows = []
    for w in sorted(spaces, key=lambda w: (not w.get("current"), not (w.get("window_count") or w.get("name")), w.get("workspace", 0))):
        n, name, count = w.get("workspace"), w.get("name") or "", w.get("window_count", 0)
        title = f"{n}: {name}" if name else f"Workspace {n}"
        if str(n) not in C.WORKSPACES or (rest and not ui.words_match(rest, title)): continue
        entries = [C.fill_entry("Rename", "pencil", f"ts :rename ws {n} "), C.fill_entry("Set Accent", "palette", f"ts :accent {n} ")]
        if count: entries.append(C.fill_entry("Close Workspace", "trash", f"ts :confirm ws-close {n}"))
        rows.append(ui.R(title, "", C.act("ws-select", str(n)), "current" if w.get("current") else (f"{count} panes" if count else "empty"), C.glyph("grid"), entries))
    return rows


# ═══ the Inbox and paste buffers
def item_title(item):
    return next((C.text(item[k]) for k in ("summary", "title", "text", "prompt", "message", "name") if isinstance(item.get(k), str) and item[k].strip()), "Inbox item")
def inbox_view(rest):
    att, err = data.attention()
    if err: return [ui.err_row(f"tuios: {err}")]
    rows = [ui.R(item_title(i), "", C.act("palette", "prefix_inbox"), str(i.get("kind", "")), C.glyph("inbox")) for i in att.get("items") or [] if isinstance(i, dict)]
    counts = ", ".join(f"{n} {k}" for k, n in sorted((att.get("counts") or {}).items()) if n)
    rows.append(ui.R("Open Inbox", counts or "Nothing is waiting", C.act("palette", "prefix_inbox"), "", C.glyph("bell")))
    return [r for r in rows if not rest or ui.words_match(rest, r["title"], r["hint"])]
def buffer_rows(rest):
    names, err = data.buffers()
    if err: return [ui.err_row(f"tuios: {err}")]
    rows = [ui.R(n, "", C.act("buffer-paste", n), "paste", C.glyph("paste"), [
        C.act_entry("Copy To Clipboard", "copy", "buffer-copy", n), C.act_entry("Delete Buffer", "trash", "buffer-delete", n, then="ts buffers ")])
        for n in names if not rest or ui.words_match(rest, n)]
    return rows or [ui.notice("No paste buffers", "ts ")]


# ═══ typed-input views
def tokens(rest, n):
    parts = rest.split(None, n)
    return parts + [""] * (n + 1 - len(parts))
def rename_view(rest):
    kind, target, name = tokens(rest, 2)
    spec = {"session": ("session-rename", TOKEN.fullmatch(target)), "pane": ("pane-rename", C.UUID_RE.fullmatch(target)),
            "ws": ("ws-rename", target in C.WORKSPACES)}.get(kind)
    if not spec or not spec[1]: return [ui.err_row("rename: expected session NAME, pane ID or ws N")]
    back = f"ts :rename {kind} {target} "
    if not name.strip():
        return [ui.R("Type the new name", "", INERT, "", C.glyph("pencil"))] + ([ui.R("Clear The Name", "", C.act(spec[0], target, "", then="ts navigation "), "", C.glyph("cancel"))] if kind in ("ws", "pane") else [])
    return [ui.R(f"Rename To {C.text(name)}", "", C.act(spec[0], target, name.strip(), then={"session": "ts session ", "pane": "ts window ", "ws": "ts navigation "}[kind]), "", C.glyph("pencil"))]
def accent_view(rest):
    n, color = tokens(rest, 1)[:2]
    if n not in C.WORKSPACES: return [ui.err_row("accent: expected a workspace 1-9")]
    rows = [ui.R("Clear The Accent", "", C.act("ws-accent", n, "", then="ts navigation "), "", C.glyph("cancel"))]
    return ([ui.R(f"Set Accent To {C.text(color)}", "", C.act("ws-accent", n, color.strip(), then="ts navigation "), "", C.glyph("palette"))] if color.strip() else [ui.R("Type a colour name or #hex", "", INERT, "", C.glyph("palette"))]) + rows
def note_view(rest):
    session, text = tokens(rest, 1)[:2]
    if not TOKEN.fullmatch(session): return [ui.err_row("note: expected a session name")]
    rows = [ui.R("Clear The Note", "", C.act("session-note", session, "", then="ts session "), "", C.glyph("cancel"))]
    return ([ui.R(f"Set Note: {C.text(text)}", "", C.act("session-note", session, text.strip(), then="ts session "), "", C.glyph("note"))] if text.strip() else [ui.R("Type the note", "", INERT, "", C.glyph("note"))]) + rows
def new_view(rest):
    name = rest.strip()
    if not name: return [ui.R("Type a session name", "", INERT, "", C.glyph("plus"))]
    if not TOKEN.fullmatch(name): return [ui.err_row("session names use letters, digits and . _ : @ + -", "ts :new ")]
    return [ui.R(f"Create Session {name}", "", C.act("session-new", name), "", C.glyph("plus"))]
def save_view(rest):
    name = rest.strip()
    if not name: return [ui.R("Type a layout name", "", INERT, "", C.glyph("layout"))]
    if not TOKEN.fullmatch(name): return [ui.err_row("layout names use letters, digits and . _ : @ + -", "ts :save ")]
    return [ui.R(f"Save Layout {name}", "", C.act("template-save", name, then="ts templates "), "", C.glyph("layout"))]
def move_view(rest):
    pid, filt = tokens(rest, 1)[:2]
    if not C.UUID_RE.fullmatch(pid): return [ui.err_row("move: expected a pane id")]
    rows = [ui.R(f"Workspace {n}", "", C.act("pane-move", pid, n), "", C.glyph("grid")) for n in C.WORKSPACES if not filt.strip() or ui.words_match(filt, f"workspace {n}")]
    return rows or [ui.notice("No workspace matches", f"ts :move {pid} ")]
def confirm_view(rest):
    verb, *args = rest.split() or [""]
    template = CONFIRM.get(verb)
    if template is None or not all(TOKEN.fullmatch(a) or C.UUID_RE.fullmatch(a) or a in C.WORKSPACES for a in args):
        return [ui.err_row("confirm: unsupported action")]
    return ui.confirm_rows(template.format(*(short(a) if C.UUID_RE.fullmatch(a) else a for a in args)), verb, args, "ts ")
