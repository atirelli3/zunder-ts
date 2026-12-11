#!/usr/bin/env python3
# @zunder.name   tuios
# @zunder.prefix ts
# @zunder.help ts — status row and every command below
# @zunder.help ts <text> — search every command and every command-palette action
# @zunder.help ts <category> [filter] — one of window, layout, navigation, session, agents, view, run, clipboard, keybind, files; panes, workspaces, sessions, agents and the layout extras lead their category
# @zunder.help ts ws|panes|sessions [filter] — aliases of navigation, window and session
# @zunder.help ts templates [filter] — saved layout templates: load, save, delete, export
# @zunder.help ts look [filter] — the applied look, the gallery, apply, remove, export, share
# @zunder.help ts config [path] [value] — every settable option: search, read, set, reset; apply, edit, prune, reset the file
# @zunder.help ts theme [filter] — pick a theme, reload theme files, import a colour scheme
# @zunder.help ts inbox [filter] — what is waiting for you across agents
# @zunder.help ts buffers [filter] — paste buffers: paste, copy, delete
# @zunder.help ts server [filter] — reload config, restart or stop the daemon, doctor, logs, keybindings, tutor, version
# ts: drives the tuios terminal window manager. Palette actions run in the attached client through
# `tuios run-command -s SESSION Action NAME`; everything else is a tuios CLI call.
import os, sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(sys.argv[0])), "ts.d"))
import entry
import router


def main(argv): entry.main(argv, router.build)


if __name__ == "__main__":
    main(sys.argv[1:])
