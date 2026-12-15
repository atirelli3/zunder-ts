# tuios

status row and every command below

Part of the [zunder](https://github.com/atirelli3/zunder) launcher plugin set used by [archx](https://github.com/atirelli3/archx) — see it listed in [zunder-plugins](https://github.com/atirelli3/zunder-plugins). Vendored into archx by commit + sha256 pin in `tools/vendor/zunder-plugins.txt`.

## Commands

- `ts` — status row and every command below
- `ts <text>` — search every command and every command-palette action
- `ts <category> [filter]` — one of window, layout, navigation, session, agents, view, run, clipboard, keybind, files, panes, workspaces, sessions, agents and the layout extras lead their category
- `ts ws|panes|sessions [filter]` — aliases of navigation, window and session
- `ts templates [filter]` — saved layout templates: load, save, delete, export
- `ts look [filter]` — the applied look, the gallery, apply, remove, export, share
- `ts config [path] [value]` — every settable option: search, read, set, reset, apply, edit, prune, reset the file
- `ts theme [filter]` — pick a theme, reload theme files, import a colour scheme
- `ts inbox [filter]` — what is waiting for you across agents
- `ts buffers [filter]` — paste buffers: paste, copy, delete
- `ts server [filter]` — reload config, restart or stop the daemon, doctor, logs, keybindings, tutor, version

## Demo

![tuios demo](demo.gif)

## Requirements

Needs the [zunder](https://github.com/atirelli3/zunder) launcher itself. See the plugin's own source for any further runtime dependency.
