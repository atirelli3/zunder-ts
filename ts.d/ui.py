# ts ui: the JSON row zunder reads, notice rows, and the Ctrl+K entries.
import core as C

PREFIX = "ts "

def R(title, sub="", action=None, hint="", glyph="", actions=()):
    row = {"title": C.text(title), "subtitle": C.text(sub), "glyph": glyph, "hint": C.text(hint), "actions": list(actions)}
    action = {"fill": PREFIX} if action is None else action
    if action != {}: row["action"] = action
    return row
def err_row(msg, fallback=PREFIX): return R(msg, "Enter goes back", {"fill": fallback}, "error", C.glyph("tuios"))
def notice(msg, fallback=PREFIX): return R(msg, "", {"fill": fallback}, "")
def command_row(word, title, glyph_name): return R(title, "", {"fill": f"{PREFIX}{word} "}, f"ts {word}", C.glyph(glyph_name))
def confirm_rows(title, verb, args, back):
    return [R(f"Confirm: {title}", "", C.act(verb, *args), "confirm", C.glyph("check")),
            R("Cancel", "", {"fill": back}, "", C.glyph("cancel"))]
def words_match(query, *fields):
    haystack = " ".join(C.text(f).lower() for f in fields)
    return all(w in haystack for w in query.lower().split())
def rest_of(raw, n=1): return raw.split(None, n)[n] if len(raw.split(None, n)) > n else ""
