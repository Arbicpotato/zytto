"""zytto mcp

Shows the MCP servers of your clients. All are ticked at first: what they answer is masked before the AI gets it, and they get
the names, companies, emails and phones that you type. Untick those that should be off in sessions of Zytto.
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

from . import adapters, servers


def everywhere(folder: Path) -> list[tuple[servers.Server, str]]:
    """(server, client) for each server of each client."""
    return [(s, a.name) for a in map(adapters.load, adapters.names()) for s in servers.with_choices(a.servers(folder, [], dict(os.environ))) if not s.unavailable]


def rows(folder: Path) -> list[tuple[servers.Server, str]]:
    """(server, clients): one row for each server, also if several clients have it. It is on if it is on in all of them."""
    found: dict[str, list[tuple[servers.Server, str]]] = {}
    for s, client in everywhere(folder):
        found.setdefault(s.key, []).append((s, client))
    return sorted(((replace(same[0][0], on=all(s.on for s, _ in same)), ", ".join(dict.fromkeys(c for _, c in same))) for same in found.values()), key=lambda row: (row[0].name.lower(), row[1]))


def main(args: list[str]) -> int:
    if args:
        print(__doc__)
        return 0 if args[0] in ("-h", "--help") else 2
    found = rows(Path.cwd())
    if not found:
        print("No MCP servers found for this folder. Add your mail with zytto mail, or any server in your client, such as: claude mcp add")
        return 0
    width, wide = max(len(s.name) for s, _ in found), max(len(clients) for _, clients in found)
    lines = ["".join(c if c.isprintable() else " " for c in f"{s.name:<{width}}  {clients:<{wide}}  {s.host}".rstrip()) for s, clients in found]
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print(*(f"[{'x' if s.on else ' '}] {line}" for (s, _), line in zip(found, lines)), sep="\n")
        return 0
    from .scan import FZF, tick
    if not FZF.exists():
        raise SystemExit("[zytto] setup is not complete. Run: zytto setup")
    answer = tick(lines, [n for n, (s, _) in enumerate(found) if s.on], "Ticked = used and anonymized. It gets the names and contacts you type. Not ticked = off.\n"
                  "Connectors added on claude.ai are not here: they are always off. For your mail run: zytto mail\n"
                  "Space or click = tick   Ctrl-A = all   Ctrl-D = none   Enter = save   Esc = cancel", add=False)
    if answer is None:
        print("Nothing changed.")
        return 0
    on = [s for n, (s, _) in enumerate(found) if n in answer[2]]
    keys = {s.key for s in on}
    servers.choose([s for s, _ in everywhere(Path.cwd()) if s.key in keys], [s for n, (s, _) in enumerate(found) if n not in answer[2]])
    print(f"{len(on)} on, {len(found) - len(on)} off. This counts from the next session.")
    return 0
