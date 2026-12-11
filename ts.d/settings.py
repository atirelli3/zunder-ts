# ts settings: config options (all of `tuios list-options`), themes, looks, saved layout templates, the daemon.
import core as C
import data
import manage
import ui

LIST_CAP, THEME_CAP = 60, 100


def term_row(title, glyph_name, *words): return ui.R(title, "", C.act("term", *words), "", C.glyph(glyph_name))


# ═══ config options
def config_commands(rest):
    rows = [ui.R("Apply Config", "", C.act("config-apply"), "ts config", C.glyph("reload")),
            term_row("Edit Config File", "pencil", "config", "edit"), term_row("Browse Options", "search", "config", "browse"),
            term_row("Option Origins", "info", "config", "origin"), term_row("Config Files", "list", "config", "files"),
            ui.R("Remove Default Keys", "", {"fill": "ts :confirm config-prune"}, "", C.glyph("trash")),
            term_row("Reset To Defaults", "trash", "config", "reset")]
    return [r for r in rows if not rest or ui.words_match(rest, r["title"])]
def option_row(opt, tree):
    value, source = data.option_value(opt, tree)
    path = str(opt["path"])
    entries = [{"title": "Copy Path", "copy": path}, C.act_entry("Reset To Default", "cancel", "config-set", path, data.default_text(opt), then=f"ts config {path} ")]
    return ui.R(path, "", {"fill": f"ts config {path} "}, value if source == "config" else f"{value} (default)", C.glyph("tune"), entries)
def value_choices(opt):
    if opt["type"] == "bool": return ["true", "false"]
    return [str(v) for v in opt.get("accepted") or []]
def option_page(opt, typed, tree):
    path, (value, _) = str(opt["path"]), data.option_value(opt, tree)
    detail = C.text(opt.get("description", ""))
    rows = [ui.R(path, detail[:160], manage.INERT, value, C.glyph("tune"), [{"title": "Copy Path", "copy": path}])]
    choices = value_choices(opt)
    if choices: rows += [ui.R(c, "", C.act("config-set", path, c, then=f"ts config {path} "), "current" if c == value else "", C.glyph("check" if c == value else "tune")) for c in choices
                         if not typed or typed.lower() in c.lower()]
    elif typed: rows.append(ui.R(f"Set To {C.text(typed)}", "", C.act("config-set", path, typed, then=f"ts config {path} "), "", C.glyph("pencil")))
    else:
        limits = f"{opt['min']} to {opt['max']}" if "min" in opt and "max" in opt else str(opt["type"])
        rows.append(ui.R("Type a value", "", manage.INERT, f"{limits} {opt.get('unit', '')}".strip(), C.glyph("pencil")))
    default = opt.get("default", "")
    rows.append(ui.R("Reset To Default", "", C.act("config-set", path, data.default_text(opt), then=f"ts config {path} "), data.render_value(default), C.glyph("cancel")))
    return rows
def sections(opts, rest):
    counts = {}
    for o in opts:
        if not o.get("deprecated"): counts[o["section"]] = counts.get(o["section"], 0) + 1
    return [ui.R(s.title(), "", {"fill": f"ts config {s}."}, f"{n} options", C.glyph("list")) for s, n in sorted(counts.items()) if not rest or ui.words_match(rest, s)]
def config_view(rest):
    opts, err = data.options()
    if err: return [ui.err_row(f"tuios: {err}")]
    tree, terr = data.config_tree()
    warn = [ui.err_row(terr, "ts config ")] if terr else []
    by_path = {str(o["path"]): o for o in opts}
    head, _, typed = rest.partition(" ")
    if head in by_path: return warn + option_page(by_path[head], typed.strip(), tree)
    if not rest.strip(): return warn + config_commands("") + sections(opts, "")
    live = [o for o in opts if not o.get("deprecated") and ui.words_match(rest, o["path"])]
    rows = warn + config_commands(rest) + [option_row(o, tree) for o in live[:LIST_CAP]]
    if len(live) > LIST_CAP: rows.append(ui.notice(f"{len(live) - LIST_CAP} more: keep typing to narrow", f"ts config {rest}"))
    return rows or [ui.notice(f'No option matches "{rest}"', "ts config ")]


# ═══ themes, looks, layout templates
def theme_view(rest):
    if rest.startswith("import"):
        source = rest[6:].strip()
        if not source: return [ui.R("Type a path or URL", "", manage.INERT, "", C.glyph("import_"))]
        return [ui.R(f"Import {C.text(source)}", "", C.act("theme-import", source), "", C.glyph("import_"))]
    found, err = data.themes(rest.strip())
    if err: return [ui.err_row(f"tuios: {err}")]
    active, names = found.get("active", ""), found["themes"]
    rows = [ui.R(n, "", C.act("theme-set", n), "active" if n == active else "", C.glyph("check" if n == active else "palette")) for n in sorted(names, key=lambda n: (n != active, n))][:THEME_CAP]
    if int(found.get("matched", len(names))) > len(rows): rows.append(ui.notice(f"Showing {len(rows)} of {found['matched']}: type to filter", f"ts theme {rest}"))
    return rows + [ui.R("Reload Theme Files", "", C.act("theme-reload"), "", C.glyph("reload")), ui.R("Import Theme File", "", {"fill": "ts theme import "}, "", C.glyph("import_"))]
def look_view(rest):
    if rest.startswith("apply"):
        source = rest[5:].strip()
        if not source: return [ui.R("Type a look name, URL or path", "", manage.INERT, "", C.glyph("palette"))]
        return [ui.R(f"Apply Look {C.text(source)}", "", C.act("look-apply", source), "", C.glyph("palette"))]
    if rest.startswith("gallery"): return gallery_rows(rest[7:].strip())
    current, err = data.look_current()
    if err: return [ui.err_row(f"tuios: {err}", "ts look ")]
    rows = [ui.R(current, "", manage.INERT, "current", C.glyph("palette")),
            ui.R("Browse Gallery", "", {"fill": "ts look gallery "}, "ts look gallery", C.glyph("search")),
            ui.R("Apply From URL Or File", "", {"fill": "ts look apply "}, "", C.glyph("import_")),
            term_row("Pick From Gallery", "search", "look", "pick"), term_row("Export My Look", "export", "look", "export"),
            term_row("Share My Look", "share", "look", "share"), ui.R("Remove The Look", "", {"fill": "ts :confirm look-remove"}, "", C.glyph("trash"))]
    return [r for r in rows if not rest or ui.words_match(rest, r["title"])]
def gallery_rows(filter_text):
    names, err = data.look_gallery()
    if err: return [ui.notice(f"Gallery: {err}", "ts look ")]
    rows = [ui.R(n, "", C.act("look-apply", n), "gallery", C.glyph("palette")) for n in names if not filter_text or ui.words_match(filter_text, n)]
    return rows or [ui.notice("The gallery has no matching look", "ts look gallery ")]
def template_view(rest):
    names, err = data.layouts()
    if err: return [ui.err_row(f"tuios: {err}")]
    rows = [ui.R(n, "", C.act("template-load", n), "load", C.glyph("layout"), [
        C.fill_entry("Delete Layout", "trash", f"ts :confirm template-delete {n}"), C.act_entry("Export As Tape", "export", "term", "layout", "export", n)])
        for n in names if not rest or ui.words_match(rest, n)]
    if rest: return rows or [ui.notice(f'No layout matches "{rest}"', "ts templates ")]
    return (rows or [ui.notice("No saved layouts", "ts templates ")]) + [ui.R("Save Current Layout", "", {"fill": "ts :save "}, "", C.glyph("plus"))]


# ═══ the daemon
def server_view(rest):
    version = C.first_line(data.tuios("--version").out) or "tuios"
    rows = [ui.R("Reload Config", "", C.act("config-apply"), "", C.glyph("reload")),
            ui.R("Restart Daemon", "", {"fill": "ts :confirm server-restart"}, "", C.glyph("power")),
            ui.R("Stop Daemon", "", {"fill": "ts :confirm server-kill"}, "", C.glyph("stop")),
            term_row("Doctor: Agents", "help", "doctor", "agents"), term_row("Doctor: Shell Integration", "help", "doctor", "shell"),
            term_row("Doctor: Keep Awake", "help", "doctor", "keep-awake"), term_row("Daemon Logs", "list", "logs"),
            term_row("Daemon Clients", "session", "list-clients"), term_row("Hooks", "list", "list-hooks"),
            term_row("Dock Components", "list", "list-dock-components"), term_row("Linked Machines", "server", "hosts"),
            term_row("Keybindings", "keyboard", "keybinds", "list"), term_row("Keybinding Conflicts", "keyboard", "keybinds", "doctor"),
            term_row("Changed Keybindings", "keyboard", "keybinds", "list-custom"), term_row("Tutor", "help", "tutor"),
            ui.R(f"Version: {C.text(version)}", "", {"copy": C.text(version)}, "copy", C.glyph("info"))]
    return [r for r in rows if not rest or ui.words_match(rest, r["title"])]
