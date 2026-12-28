"""Values that belong together: {name: "Blue River", address: "12 Green Hill"}, and the same in Python, PHP, YAML, or in a message, line by line.

The word name says little: a program, a file and a button have one too. Beside an address or a phone number it is the name of somebody.
The findings have the source "column", as those of the tables in fields.py."""
from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from .columns import about_somebody, fits, is_caption, meaning
from .spans import Span

_NAME = re.compile(r"""(?<![\w-])((?:[^\W\d][\w-]{0,30} ){0,2}[^\W\d][\w-]{0,30})\\?["'`]?\**[ ]{0,3}(?:=>|[:=](?!=))""")  # a quick look at all that has a value
_QUOTE = r"""\\?["'`]"""
_TOKEN = re.compile(rf"""
    (?P<open>[{{(\[]) | (?P<close>[}})\]])
    | (?<![\w$.])(?:{_QUOTE})?(?P<key>[^\W\d][\w\ -]{{0,39}}?)(?:{_QUOTE})?[ ]{{0,3}}(?P<sep>:|=>|=(?![=>]))\s{{0,3}}
      (?:(?P<quote>{_QUOTE})(?P<value>(?:(?!(?P=quote))(?:\\.|[^\\\n])){{0,200}})(?P=quote))?
    | (?P<other>{_QUOTE})(?:(?!(?P=other))(?:\\.|[^\\\n]))*(?P=other)""", re.X)
_JOINS = {"{": (":", "=>"), "(": ("=", ":"), "[": ("=>",)}  # what stands between a name and its value inside of these brackets
# One in a line: - name: Blue River. Also as Read and git diff show it
_LINE = re.compile(r"""(?:[ \t]*\d+[\t→])?(?P<before>[ \t+*>|#/-]*)["']?(?P<key>[^\W\d][\w ./#()-]{0,39}?)\**["']?[ \t]*(?::\**(?=\s|$)|=(?![=>]))[ \t]*(?P<value>.*?),?\s*""")
_QUOTED = re.compile(r"""(["'`])(.*)\1""")
_CODE = re.compile(r"""[()\[\]{}"`<>]|\w\.\w+\.""")
_BRACKETS = re.compile(r"(?:[ \t]*\d+[\t→])?(?P<before>[ \t+-]*)[\[\]{}(),;]*\s*")


@dataclass
class _Record:
    about: str  # what it is called: customers, address
    parent: _Record | None
    level: int = 0
    joins: tuple[str, ...] = ()
    sure: bool = False  # is it about somebody?
    cells: list[tuple[str, int, int]] = field(default_factory=list)

    def values(self, text: str) -> Iterator[Span]:
        if len(self.cells) < 2 and not self.parent:  # a value alone with its label is the job of the other rules
            return
        found = []
        for name, a, b in self.cells:
            label, people = meaning(name)
            if fits(label, text[a:b]) and not is_caption(text[a:b]):
                found.append(Span(a, b, label, "column"))
                self.sure |= people
        if self.sure and self.parent and meaning(self.about)[1]:  # address: {street: …} belongs to somebody too
            self.parent.sure = True
        if self.sure or about_somebody(self.about):
            yield from found


def _in_brackets(text: str) -> Iterator[Span]:
    record, name = None, ""
    for m in _TOKEN.finditer(text):
        if m["open"]:
            record = _Record(name or (record.about if record else ""), record, joins=_JOINS[m["open"]])
        elif m["close"] and record:
            yield from record.values(text)
            record = record.parent
        elif m["key"] and record and m["sep"] in record.joins:
            record.cells.append((m["key"], *m.span("value")))  # what is no text, such as another record, has none
        name = m["key"] or "" if m["value"] is None else ""
    while record:
        yield from record.values(text)
        record = record.parent


def _in_lines(text: str) -> Iterator[Span]:
    record, name, at = None, "", 0
    for line in text.split("\n"):
        start, at = at, at + len(line) + 1
        m = _LINE.fullmatch(line) if len(line) < 300 else None
        level = len(m["before"]) if m else len(b["before"]) if (b := _BRACKETS.fullmatch(line)) else -1
        if not line.strip():
            continue
        while record and (record.level > level or m and record.level == level and any(m["key"] == key for key, *_ in record.cells)):
            yield from record.values(text)
            name, record = record.about, record.parent
        if not m:
            continue
        if not record or record.level < level:
            record = _Record(name, record, level)
        a, b = m.span("value")
        if quoted := _QUOTED.fullmatch(m["value"]):
            a, b = a + 1, b - 1
        name = "" if m["value"] else m["key"]
        record.cells.append((m["key"], start + a, start + b if quoted or not _CODE.search(m["value"]) else start + a))
    while record:
        yield from record.values(text)
        record = record.parent


def detect(text: str) -> Iterator[Span]:
    if any(meaning(name)[1] or about_somebody(name) for name in set(_NAME.findall(text))):
        yield from _in_brackets(text)
        yield from _in_lines(text)
