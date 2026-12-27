"""Values that the text itself names: the column of a table, the key of a JSON object.

The models read sentences. In 9236,Sean,Davies,1950-09-19 nothing says what is what, except the first line of the file:
id,first_name,last_name,birth_date. The same goes for psql and markdown tables, SQL INSERT and "lastName": "Davies".

A finding has the source "column": it is believed, but one plain word such as Mark is hidden only where it stands."""
from __future__ import annotations

import re
from collections.abc import Iterator

from . import records
from .columns import about_somebody, fits, meaning
from .patternfiles import PATTERNS
from .spans import Span

_START = re.compile(r"[ \t]*\d+[\t→]|[+-](?![+-]|\d)")  # as shown by Read and git diff
_CELL = {sep: re.compile(rf'[ ]*(?:"((?:[^"\n]|"")*)"|\'((?:[^\'\n]|\'\')*)\'|([^{re.escape(sep)}\n]*))[ ]*(?:{re.escape(sep)}|$)') for sep in ",;\t|"}
_RULE = re.compile(r"[\s|+:=-]*")
_INSERT = re.compile(r"(?i)\binsert\s+into\s+([\w.\"`\[\]]{1,80})\s*\(([^()]{3,2000})\)\s*values\s*")
_ROW = re.compile(r"[\s,]*\(((?:'(?:[^']|'')*'|[^'()])*)\)")
_KEY = PATTERNS.regex(r"""(?i)(?<![A-Za-z])({person_key})\\?["']?\s{0,3}[:=]\s{0,3}(?:\\?(["']))([^"'\\\n]{2,60})\\?\2""")
_CAPTION = PATTERNS.regex("{caption}")


def _cells(line: str, at: int, sep: str) -> list[tuple[int, int]]:
    """Where the values of a row are, without quotes and spaces."""
    out, pos = [], 0
    while pos <= len(line):
        m = _CELL[sep].match(line, pos)
        if not m:
            return []
        group = m.lastindex
        a, b = m.span(group)
        while a < b and line[b - 1] in " \r":
            b -= 1
        out.append((at + a, at + b))
        if m.end() == len(line) and not line.endswith(sep, pos) or m.end() == pos:
            break
        pos = m.end()
    return out


def _header(names: list[str], table: str = "") -> list[str | None]:
    """The label of each column. All None unless something in it is about people, or the table is: customers."""
    if len(names) < 2 or not all(re.fullmatch(r"[^\W\d][\w .#/()-]{0,39}|#?", n) for n in names):
        return []
    found = [meaning(n) for n in names]
    if about_somebody(table) or any(personal for _, personal in found):
        return [label for label, _ in found]
    return [label if label in ("SECRET", "USERNAME") else None for label, _ in found]


def _values(text: str, labels: list[str | None], cells: list[tuple[int, int]]) -> Iterator[Span]:
    for label, (a, b) in zip(labels, cells):
        if fits(label, text[a:b]):
            yield Span(a, b, label, "column")


def _tables(text: str) -> Iterator[Span]:
    labels, sep, at, prefixed = [], "", 0, False
    for line in text.split("\n"):
        m, begin = _START.match(line), at
        at += len(line) + 1
        if m and (prefixed or not labels):  # 9236<tab>Sean is a row, not line 9236
            line, begin = line[m.end():], begin + m.end()
        body = line
        if labels:
            if _RULE.fullmatch(body) and body.strip():
                continue  # ----+---- under the names
            cells = _cells(body, begin, sep)
            if len(cells) == len(labels):
                yield from _values(text, labels, cells)
                continue
            labels = []
        for sep in "\t;|,":
            if body.count(sep) and len(body) < 2000:
                cells = _cells(body, begin, sep)
                labels = _header([text[a:b] for a, b in cells])
                if any(labels):
                    prefixed = bool(m)
                    break
                labels = []


def _inserts(text: str) -> Iterator[Span]:
    for m in _INSERT.finditer(text):
        labels, pos = _header([n.strip(" \n\r\t\"`[]") for n in m[2].split(",")], m[1]), m.end()
        while any(labels) and (row := _ROW.match(text, pos)):
            cells = _cells(row[1].replace("\n", " "), row.start(1), ",")
            if len(cells) == len(labels):
                yield from _values(text, labels, cells)
            pos = row.end()


def detect(text: str) -> Iterator[Span]:
    yield from _tables(text)
    if "(" in text:
        yield from _inserts(text)
    yield from records.detect(text)
    for m in _KEY.finditer(text):
        value = m[3].strip()
        if PATTERNS.fits["PERSON"].fullmatch(value) and not _CAPTION.search(value):
            yield Span(m.start(3), m.end(3), "PERSON", "column")
