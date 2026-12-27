"""Pieces of letters, digits and signs without a space: passwords, licence plates, account codes. But code has such pieces too."""
from __future__ import annotations

import re
from collections.abc import Callable, Iterator

from ..spans import Span
from .numbers import digits, with_letters
from .view import without

_PIECE = re.compile(r"[@$!#%&^]?[^\W_](?:[\w.@$!#%&^+~-]|\*(?=\w))*")  # without quotes, brackets, slashes: K7m!R2n@P5t#9
_RUN = re.compile(r"[^\W_]+")
_LETTERS = re.compile(r"[^\W\d_]+")
_OPERAND = re.compile(r"[^*+%&^~]+")
_LEAST = 3  # so many digits in one piece with letters are no quantity, as in GX471KD: nobody has to count with it

_PASSWORD = re.compile(r"(?=.*[A-ZÀ-Þ])(?=.*[a-zß-ÿ])(?=.*\d).*[^\W_][@$!#%&^*]")
_NEVER_CODE = re.compile(r"[^\W_][@!]+[^\W_]")  # no language joins words with these. But x0*Width+y2, Outer$1 and page.js#L20 are code
_QUOTES = {"''", '""', "``"}


def passwords(view: str) -> Iterator[Span]:
    """A capital, a small letter, a digit and a sign: K7m!R2n. If it could be code too, only in quotes: "Blue%42Sky"."""
    for piece in _PIECE.finditer(view):
        text, (start, end) = piece[0].rstrip(".-"), piece.span()
        if _PASSWORD.match(text) and (_NEVER_CODE.search(text) or view[max(0, start - 1):start] + view[end:end + 1] in _QUOTES):
            yield Span(start, start + len(text), "SECRET", "word")


def mixed(view: str, shortest: int, known: Callable[[str], bool]) -> Iterator[Span]:
    """Letters and digits that are no words belong together: FR76-2005-12, sc1995."""
    for piece in _PIECE.finditer(view):
        for part in _OPERAND.finditer(piece[0].rstrip(".-")):
            value = part[0].strip("@$!#.-")
            if not _LETTERS.search(value) or any(len(word) > 3 and known(word) for word in _LETTERS.findall(value)):
                continue
            # Not the digits of x86 and sha256, or of numbers such as 100ms-200ms: 55e7 is one too, but the UUID around it is not
            rest = without(part[0], with_letters(part[0], shortest), " ")
            if digits("".join(run for run in _RUN.findall(rest) if not known(run))) >= _LEAST:
                start = piece.start() + part.start() + part[0].index(value)
                yield Span(start, start + len(value), "ID", "word")
