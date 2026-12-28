"""The text files of --zytto-code. Those of the user are in ~/.local/share/zytto, where an update does not touch them."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path

from .. import DATA

OWN, BUILT_IN = DATA / "zytto", Path(__file__).parent


def find(folder: str, ending: str, places: Iterable[Path] | None = None) -> Iterator[tuple[str, Path]]:
    """(key, path) of each file, those of the user first. zytto config remembers the key."""
    for place in places or (OWN, BUILT_IN):
        for path in sorted((place / folder).glob(f"*{ending}")):
            yield f"{folder}/{'own/' if place == OWN else ''}{path.name}", path


def used(files: Iterable, off: set[str]) -> list:
    """The files that the user did not untick. One with a mistake is never left out silently: something could stay readable."""
    out = [f for f in files if f.key not in off]
    for f in out:
        if f.error:
            raise SystemExit(f"[zytto] {f.path} cannot be used: {f.error}. Correct it, or untick it in: zytto config")
    return out
