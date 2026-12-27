"""Everything specific that the program knows, such as what a password is called in seven languages, is in patterns/*.toml: see the README.md there.
The code has only the general ways to use it."""
from __future__ import annotations

import re
import tomllib
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from .spans import Span

FOLDER = Path(__file__).parent / "patterns"
_NAME = re.compile(r"\{([a-z_]+)\}")  # not {2,8}
Check = Callable[[re.Match, str], str | None]  # the value to hide, maybe shorter than what the pattern found


@dataclass(frozen=True)
class Rule:
    label: str
    regex: re.Pattern
    group: int
    needs: re.Pattern | None
    unless: re.Pattern | None
    check: Check | None
    fallback: bool  # used only where the other rules found no value with this label

    def find(self, text: str) -> Iterator[Span]:
        for m in self.regex.finditer(text):
            value = m[self.group]
            if self.needs and not self.needs.search(value) or self.unless and self.unless.search(value) or self.check and not (value := self.check(m, value)):
                continue
            start = m.start(self.group)
            if self.label == "SECRET" and value[-1:] == ")" and "(" not in value:  # (https://…?token=ab12…)
                value = value.rstrip(")")
            if len(value) > 2 and value[0] in "\"'" and value[-1] == value[0]:
                value, start = value[1:-1], start + 1
            yield Span(start, start + len(value), self.label, "rules")


@dataclass(frozen=True)
class Column:
    label: str
    names: list[str]
    regex: re.Pattern
    people: bool  # says by itself that the table is about people


class Patterns:
    def __init__(self, folder: Path = FOLDER):
        files = [tomllib.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.toml"))]
        self.words: dict[str, list[str] | str] = {}
        for name, found in (item for f in files for item in f.get("words", {}).items()):
            if name in self.words:
                raise ValueError(f"two files in {folder} have words called {name}")
            self.words[name] = found
        self._rules = [entry for f in files for entry in f.get("rule", [])]
        self.columns = [Column(c["label"], c["names"], self.regex(rf"(?i)(?:.*\b)?(?:{'|'.join(c['names'])})"), c.get("people", False)) for f in files for c in f.get("column", [])]
        self.fits = {label: re.compile(pattern) for f in files for label, pattern in f.get("fits", {}).items()}

    def _fill(self, pattern: str) -> str:
        def one(m: re.Match) -> str:
            found = self.words[m[1]]
            return self._fill(found) if isinstance(found, str) else f"(?:{'|'.join(map(self._fill, found))})"
        return _NAME.sub(one, pattern)

    def regex(self, pattern: str | list[str]) -> re.Pattern:
        """{name} in it stands for the words with that name, of any file. A list is one long pattern in parts."""
        return re.compile(self._fill("".join(pattern)))

    def set(self, name: str) -> frozenset[str]:
        return frozenset(self.words[name])

    def rules(self, checks: dict[str, Check]) -> tuple[Rule, ...]:
        """checks: the functions that a rule can name, for what no pattern can say."""
        def rule(label, pattern, group=0, needs=None, unless=None, check=None, fallback=False):
            return Rule(label, self.regex(pattern), group, needs and self.regex(needs), unless and self.regex(unless), check and checks[check], fallback)
        return tuple(rule(**entry) for entry in self._rules)  # a field with a wrong name stops here


PATTERNS = Patterns()
