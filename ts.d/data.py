# ts data: everything is read live from tuios (JSON) and config.toml; each reader returns (value, err), err "" when fine.
import json, os, tomllib

import core as C

NO_CLIENT = "No tuios client attached"


def tuios(*args, timeout=C.TIMEOUT): return C.run(C.TUIOS, *args, timeout=timeout)
def tj(*args):
    done = tuios(*args)
    if done.rc: return None, C.first_line(done.err) or C.first_line(done.out) or f"tuios exited {done.rc}"
    try: return json.loads(done.out), ""
    except ValueError: return None, "tuios returned invalid JSON"
def field(args, key, kind):
    data, err = tj(*args)
    if err: return None, err
    value = data.get(key) if isinstance(data, dict) else None
    return (value, "") if isinstance(value, kind) else (None, f"tuios gave no {key}")


# ═══ sessions and what is attached
def sessions():
    data, err = tj("ls", "--json")
    return (data, "") if isinstance(data, list) else (None, err or "tuios gave no session list")
def current(session_list):
    attached = [s for s in session_list if s.get("attached")]
    return max(attached, key=lambda s: s.get("last_active", 0))["name"] if attached else None
def panes(session): return field(("list-windows", "--json", "-s", session), "windows", list)
def workspaces(session): return field(("list-workspaces", "--json", "-s", session), "workspaces", list)
def agents(session): return field(("list-agents", "--json", "-s", session), "agents", list)


# ═══ the palette
def action_category(a): return "user" if str(a.get("name", "")).startswith("user:") else str(a.get("category", "")).lower()
def actions(): return field(("actions", "--json"), "actions", list)
def by_category(action_list):
    groups = {}
    for a in action_list: groups.setdefault(action_category(a), []).append(a)
    return groups


# ═══ options and config.toml
def options(): return field(("list-options", "--json"), "options", list)
def config_path(): return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "tuios", "config.toml")
def config_tree():
    try:
        with open(config_path(), "rb") as f: return tomllib.load(f), ""
    except FileNotFoundError: return {}, ""
    except (OSError, tomllib.TOMLDecodeError) as e: return {}, f"config.toml: {C.first_line(str(e)) or type(e).__name__}"
def default_text(opt):
    d = opt.get("default", "")
    return ("true" if d else "false") if isinstance(d, bool) else str(d)
def render_value(v):
    if isinstance(v, bool): return "true" if v else "false"
    return "(none)" if v in (None, "") else C.text(v)
def option_value(opt, tree):
    node = tree
    for part in str(opt["path"]).split("."):
        if not isinstance(node, dict) or part not in node: return render_value(opt.get("default")), "default"
        node = node[part]
    return render_value(node), "config"


# ═══ themes, layouts, looks, buffers, inbox
def themes(filter_text=""):
    data, err = tj("list-themes", "--json", *(("--filter", filter_text) if filter_text else ()))
    if not isinstance(data, dict) or not isinstance(data.get("themes"), list): return None, err or "tuios gave no themes"
    return data, ""
def named(items):
    names = [i if isinstance(i, str) else str(i.get("name") or i.get("id") or "") for i in items if isinstance(i, (str, dict))]
    return [n for n in names if n]
def layouts():
    data, err = tj("layout", "list", "--json")
    return (named(data), "") if isinstance(data, list) else (None, err or "tuios gave no layouts")
def buffers():
    items, err = field(("list-buffers", "--json"), "buffers", list)
    return (named(items), "") if items is not None else (None, err)
def attention():
    data, err = tj("list-attention", "--json")
    return (data, "") if isinstance(data, dict) else (None, err or "tuios gave no inbox")
def look_current():
    done = tuios("look", "show")
    if done.rc: return None, C.first_line(done.err) or C.first_line(done.out) or f"tuios exited {done.rc}"
    return C.first_line(done.out) or "No look is applied.", ""
def look_gallery():
    done = tuios("look", "list", "--json")
    if done.rc: return None, C.first_line(done.err) or C.first_line(done.out) or "the look gallery is unreachable"
    try: data = json.loads(done.out)
    except ValueError: return None, "tuios gave no JSON for the look gallery"
    items = data.get("looks", data.get("items")) if isinstance(data, dict) else data
    return (named(items), "") if isinstance(items, list) else (None, "tuios gave no looks")
