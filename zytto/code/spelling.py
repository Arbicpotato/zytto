"""Case changes requested by the model for identifiers in local file calls only."""
from __future__ import annotations

import re

from ..policy import PLACEHOLDER
from ..privacy import _pieces

_CHANGE = re.compile(r"\{\{(lower|upper|snake|camel|pascal|kebab):(" + PLACEHOLDER.pattern + r")\}\}")
_IDENTIFIER = re.compile(r"[\w\u0300-\u036f]+(?:[ -][\w\u0300-\u036f]+)*")


def change(style: str, word: str) -> str:
    if style == "lower":
        return word.lower()
    if style == "upper":
        return word.upper()
    parts = [piece[a:b] for piece in re.split("[ _-]+", word) if piece for a, b in _pieces(piece)]
    if style in ("snake", "kebab"):
        return ("_" if style == "snake" else "-").join(p.lower() for p in parts)
    return "".join(p.lower() if style == "camel" and i == 0 else p[:1].upper() + p[1:] for i, p in enumerate(parts))


def spell(text, engine):
    """Use a real session tag for each derived spelling. Never interpret paths or secrets."""
    def replace(m):
        style, tag = m.groups()
        label = tag.rsplit("_", 1)[0]
        word = engine.by_tag.get(tag, "")
        if label not in engine.code.names | {"WORD"} or len(word) > 256 or not _IDENTIFIER.fullmatch(word) or not any(c.isalpha() for c in word):
            return m[0]
        if engine.holds_secret(word):
            return m[0]
        value = change(style, word)
        if value == word or engine.holds_secret(value):
            return tag
        return engine._tag(label, value)

    return _CHANGE.sub(replace, text)
