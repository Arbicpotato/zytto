"""What the name of a column or of a field says about its values: patterns/7-columns.toml."""
from __future__ import annotations

import re
from functools import lru_cache

from .patternfiles import PATTERNS

_NO_VALUE = PATTERNS.set("no_value")
_SOMEBODY = PATTERNS.regex(r"(?i)(?:.*\b)?{somebody}")
_ANY = re.compile("|".join(rf"(?i:\b(?:{'|'.join(c.names)})\b)" for c in PATTERNS.columns))


def _words(name: str) -> str:
    """lastName, last_name and last-name are all: last name."""
    return re.sub(r"[\W_]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)).strip()


@lru_cache(8192)  # a text has the same names again and again
def meaning(name: str) -> tuple[str | None, bool]:
    """(the label of the values, does it say by itself that all this is about people?)"""
    words = _words(name)
    return next(((c.label, c.people) for c in PATTERNS.columns if c.regex.fullmatch(words)), (None, False))


@lru_cache(8192)
def about_somebody(name: str) -> bool:
    """Is every row of customers, or of a list with this name, somebody?"""
    return bool(_SOMEBODY.fullmatch(_words(name)))


def fits(label: str | None, value: str) -> bool:
    """Does the value look like one of this kind?"""
    pattern = PATTERNS.fits.get(label)
    return bool(pattern and value.lower() not in _NO_VALUE and pattern.fullmatch(value.replace("\\'", "''")))


def is_caption(value: str) -> bool:
    """Your name, Street address: what a form shows is no value."""
    return not any(c.isdigit() for c in value) and bool(_ANY.search(_words(value)))
