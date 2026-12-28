"""The specific rules of --zytto-code. They are in text files, see patterns/README.md: nothing specific belongs in the code."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .files import find, used

# If no file that is used says it. What they mean: the files patterns/0-*.toml
SETTINGS = {"hide_from_digits": 3, "names_in_a_row": False, "names_in_a_sentence": False, "mixed_pieces": False, "small_words": ()}


@dataclass(frozen=True)
class Rule:
    name: str
    regex: re.Pattern
    choice: str = ""  # hidden only if ticked in zytto config
    old: bool = False  # a date of ten years ago or more is hidden in any case
    listed: bool = False  # words of the user, such as clients: names like any other
    readable: bool = False  # it says what everybody may read, such as error TS2345


@dataclass(frozen=True)
class Rules:
    rules: tuple[Rule, ...]
    choices: dict[str, str]  # name -> its line in zytto config
    hide_from_digits: int
    names_in_a_row: bool
    names_in_a_sentence: bool
    mixed_pieces: bool
    small_words: tuple[str, ...]


def _rule(entry: dict) -> Rule:
    if unknown := entry.keys() - {"name", "words", "digits", "pattern", "choice", "old", "readable"}:
        raise ValueError(f"unknown field {', '.join(sorted(unknown))}")
    name, words, digits, pattern = (entry.get(key) for key in ("name", "words", "digits", "pattern"))
    readable = entry.get("readable") is True
    if readable and name is None:
        name = "READABLE"
    if not isinstance(name, str) or not re.fullmatch(r"[A-Z]{2,20}", name):
        raise ValueError("name must be 2 to 20 capital letters")
    if [words, digits, pattern].count(None) != 2:
        raise ValueError(f"{name} needs one of these: words, digits, pattern")
    if words is not None:
        if not isinstance(words, list) or not words or not all(isinstance(w, str) and w.strip() for w in words):
            raise ValueError(f'the words of {name} must be a list such as ["Blue River", "Acme"]')
        # A client's multiword name may be joined in a class, environment variable or path.
        gap = r"(?:\s+|[-_]?)"
        pattern = f"(?i:{'|'.join(gap.join(map(re.escape, w.split())) for w in sorted(words, key=len, reverse=True))})"
    elif digits is not None:
        low, high = digits if isinstance(digits, list) else (digits, digits)
        pattern = rf"\d{{{int(low)},{int(high)}}}"
    hump = "(?<=[a-zß-ÿ])(?=[A-ZÀ-Þ])"  # whole words, also in dbPassword and AcmeClient
    regex = re.compile(rf"(?:(?<![^\W_])|{hump})(?:{pattern})(?:(?![^\W_])|{hump})")
    if regex.search(""):
        raise ValueError(f"the pattern of {name} also fits an empty text")
    return Rule(name, regex, str(entry.get("choice", "")), entry.get("old") is True, words is not None and not readable, readable)


@dataclass(frozen=True)
class File:
    key: str  # what zytto config remembers
    path: Path
    rules: tuple[Rule, ...] = ()
    choices: dict[str, str] = field(default_factory=dict)
    settings: dict[str, int | bool] = field(default_factory=dict)
    error: str = ""
    note: str = ""  # its first line, if that is a comment

    @property
    def about(self) -> str:
        """For zytto config."""
        names = ", ".join(dict.fromkeys(r.name for r in self.rules if not r.readable))
        return names or self.note or ", ".join(self.settings)


def _read(key: str, path: Path) -> File:
    try:
        text = path.read_text(encoding="utf-8")
        data = tomllib.loads(text)
        if unknown := data.keys() - {"rule", "choices", *SETTINGS}:
            raise ValueError(f"unknown field {', '.join(sorted(unknown))}")
        settings = {k: tuple(data[k]) if isinstance(data[k], list) else data[k] for k in SETTINGS if k in data}
        if any(type(v) is not type(SETTINGS[k]) or k == "hide_from_digits" and v < 1 for k, v in settings.items()):
            raise ValueError("hide_from_digits must be a number from 1, small_words a list, the other settings true or false")
        rules = tuple(map(_rule, data.get("rule", [])))
        choices = {k: str(v) for k, v in data.get("choices", {}).items()}
        note = text.partition("\n")[0]
        return File(key, path, rules, choices, settings, note=note.strip("# ") if note.startswith("#") else "")
    except (OSError, ValueError, TypeError, AttributeError, re.error) as e:
        return File(key, path, error=" ".join(str(e).split()))


@lru_cache(1)
def files() -> tuple[File, ...]:
    """Every file, also those that the user left out and those with a mistake."""
    return tuple(_read(key, path) for key, path in find("patterns", ".toml"))


def names() -> list[str]:
    """The placeholders that the files bring. Also of the files that are left out: a placeholder of an older session can still be in a text."""
    return list(dict.fromkeys(rule.name for f in files() for rule in f.rules if not rule.readable))


def choices(files) -> dict[str, str]:
    """name -> its line in zytto config. A choice that no file describes is shown by its name."""
    out = {r.choice: r.choice for f in files for r in f.rules if r.choice}
    for f in reversed(files):
        out.update(f.choices)
    return out


def combine(chosen) -> Rules:
    settings = dict(SETTINGS)
    for f in reversed(chosen):  # the first file wins
        settings.update(f.settings)
    return Rules(tuple(rule for f in chosen for rule in f.rules), choices(chosen), **settings)


def load(off: set[str] = frozenset()) -> Rules:
    """off: the files that are not used."""
    return combine(used(files(), off))
