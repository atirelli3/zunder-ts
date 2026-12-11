# ts router: `ts` bare = status + command rows; `ts <command> [filter]` opens a view; anything else searches every
# command word and every palette action; the internal words (rename, move, ...) are the Ctrl+K typed-input views.
import core as C
import data
import manage
import palette
import settings
import ui

PALETTE_ORDER = ("window", "layout", "navigation", "session", "agents", "view", "run", "clipboard", "keybind", "files")
TITLES = {"user": "Your Actions"}
EXTRAS = (("templates", "Layout Templates", "layers", settings.template_view), ("look", "Looks", "share", settings.look_view),
          ("config", "Config Options", "tune", settings.config_view), ("theme", "Themes", "palette", settings.theme_view),
          ("inbox", "Inbox", "inbox", manage.inbox_view), ("buffers", "Paste Buffers", "copy", manage.buffer_rows),
          ("server", "Daemon", "server", settings.server_view))
INTERNAL = {"rename": manage.rename_view, "move": manage.move_view, "accent": manage.accent_view, "note": manage.note_view,
            "new": manage.new_view, "save": manage.save_view, "confirm": manage.confirm_view}
ALIASES = {"ws": "navigation", "workspace": "navigation", "workspaces": "navigation", "sessions": "session", "pane": "window",
           "panes": "window", "windows": "window", "agent": "agents", "layouts": "templates", "looks": "look", "themes": "theme",
           "buffer": "buffers", "settings": "config", "options": "config", "tuios": "server", "daemon": "server"}


def command_rows(extra_categories=()):
    words = [c for c in PALETTE_ORDER + tuple(extra_categories)]
    rows = [ui.command_row(w, TITLES.get(w, w.title()), C.CATEGORY_GLYPHS.get(w, "tuios")) for w in words]
    return rows + [ui.command_row(w, title, glyph) for w, title, glyph, _ in EXTRAS]
def status_row():
    sess, err = data.sessions()
    if err: return ui.err_row(f"tuios: {err}")
    cur = data.current(sess)
    if cur is None: return ui.R("tuios", data.NO_CLIENT, {"fill": "ts session "}, "", C.glyph("tuios"))
    panes, perr = data.panes(cur)
    space = next((s for s in sess if s["name"] == cur), {}).get("current_workspace", "?")
    count = f"{len(panes)} panes" if panes is not None else f"panes: {perr}"
    return ui.R("tuios", f"{cur} · workspace {space} · {count}", {"fill": "ts session "}, "", C.glyph("tuios"))
def dynamic_categories():
    action_list, _ = data.actions()
    groups = data.by_category(action_list or [])
    return tuple(c for c in groups if c and c not in PALETTE_ORDER)
def bare(): return [status_row()] + command_rows(dynamic_categories())
def build(raw):
    words = raw.split()
    kw = ALIASES.get(words[0].lower(), words[0].lower()) if words else ""
    rest = ui.rest_of(raw)
    if not kw: return bare()
    if kw.startswith(":") and kw[1:] in INTERNAL: return INTERNAL[kw[1:]](rest)
    for word, _, _, view in EXTRAS:
        if kw == word: return view(rest)
    if kw in PALETTE_ORDER: return palette.category_view(kw, rest)
    extra = dynamic_categories()
    if kw in extra: return palette.category_view(kw, rest)
    return palette.search(raw.strip(), command_rows(extra)) or [ui.notice(f'No ts command matches "{raw.strip()}"')]
