"""The words that --zytto-code leaves readable: a file for each language that people speak in languages/, for each programming language in
programming/, and the files in whitelist/ (see their README.md). All count everywhere, but of another language than English, words with a
capital and words that can be a name count only in the paragraphs that are written in it: each language makes more names readable.

    house    readable, however it is written
    grant*   can be a name too: readable only in small letters
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .files import find, used

ALWAYS = "en"  # names, code and technical words are English everywhere
ENOUGH = 4  # so many English words are needed to call a paragraph English
_WORD = re.compile(r"(?<![^\W_])(?:[^\W\d_][\u0300-\u036f]*){2,}(?![^\W_])")
_GAP = re.compile(r"\n[ \t]*\n\s*")


@dataclass(frozen=True)
class File:
    key: str  # what zytto config remembers
    path: Path
    plain: frozenset[str] = frozenset()  # always readable
    names: frozenset[str] = frozenset()  # readable only in small letters
    error: str = ""

    @property
    def language(self) -> str:
        """en for languages/en.txt and en-countries.txt. The other folders have none."""
        return self.path.stem.partition("-")[0] if self.key.startswith("languages/") else ""

    @property
    def about(self) -> str:
        """For zytto config."""
        return f"{len(self.plain | self.names):,} words stay readable"


def _read(key: str, path: Path) -> File:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError) as e:
        return File(key, path, error=" ".join(str(e).split()))
    words = [normal(w) for line in lines for w in line.partition("#")[0].split()]
    if wrong := next((w for w in words if not re.fullmatch(r"\d+|[^\W_]*[^\W\d_][^\W_]*\*?", w)), None):
        return File(key, path, error=f"{wrong} is not one word or number")
    return File(key, path, frozenset(w for w in words if w[-1] != "*"), frozenset(w[:-1] for w in words if w[-1] == "*"))


def normal(word: str) -> str:
    return unicodedata.normalize("NFC", word).casefold()


@lru_cache(1)
def files() -> tuple[File, ...]:
    """Every dictionary and whitelist, also those that the user left out."""
    return tuple(_read(key, path) for folder in ("languages", "programming", "whitelist") for key, path in find(folder, ".txt"))


@dataclass(frozen=True)
class Words:
    all: frozenset[str] = frozenset()
    names: frozenset[str] = frozenset()  # those of them that count only in small letters

    @classmethod
    def of(cls, files) -> Words:
        """If two files have the same word, the first decides whether it can be a name. The files of the user come first."""
        out = cls()
        for f in files:
            out = out.then(cls(f.plain | f.names, f.names - f.plain))
        return out

    def readable(self, word: str) -> bool:
        key = normal(word)
        return len(key) == 1 or key in self.all and (word.islower() or key not in self.names)

    def then(self, other: Words) -> Words:
        """These words and the others. If both have a word, these decide whether it can be a name."""
        return Words(self.all | other.all, self.names | other.names - self.all)


class Dictionary:
    """What stays readable, and where: a language only in the paragraphs that are written in it."""

    def __init__(self, files):
        allowed = Words.of([f for f in files if not f.language])
        self.whitelist = Words.of([f for f in files if f.key.startswith("whitelist/")])  # brands and technical words
        self.languages = {name: Words.of([f for f in files if f.language == name]) for name in dict.fromkeys(f.language for f in files) if name}
        self.common = self.languages.pop(ALWAYS, Words())
        small = frozenset().union(*(words.all - words.names for words in self.languages.values()))
        english = allowed.then(self.common)  # it decides about its own words everywhere: True and Path are no names in an Italian text either
        self.base = english.then(Words(small, small))  # what counts everywhere
        self.spoken = {name: english.then(words).then(self.base) for name, words in self.languages.items()}

    def special(self, word: str) -> bool:
        """Only a whitelist has it, such as Azure. Office and Key are ordinary words too, and can be in the name of a company."""
        return self.whitelist.readable(word) and normal(word) not in self.common.all

    def language(self, text: str) -> str | None:
        """Most of the words are in that dictionary. ALWAYS: English. None: too few words to say.
        What can be a name says nothing about the language, and neither do the words of the whitelists."""
        words = [key for w in _WORD.findall(text) if not w.istitle() and (key := normal(w)) not in self.whitelist.all]
        base = sum(w in self.common.all for w in words)
        best, most = None, 1  # it needs two words that English does not have
        for name, own in self.languages.items():
            only = sum(w in own.all and w not in own.names and w not in self.common.all for w in words)
            if only > most and sum(w in own.all for w in words) > base:
                best, most = name, only
        return best or (ALWAYS if base >= ENOUGH else None)

    def paragraphs(self, text: str):
        """(start, end, the words that are readable there) for each paragraph. Too short to say: the language of the whole text."""
        if not self.languages:
            yield 0, len(text), self.base
            return
        whole, start = self.language(text), 0
        for end in [*(m.end() for m in _GAP.finditer(text)), len(text)]:
            if start < end:
                yield start, end, self.spoken.get(self.language(text[start:end]) or whole, self.base)
            start = end


def load(off: set[str] = frozenset()) -> Dictionary:
    """off: the files that are not used."""
    return Dictionary(used(files(), off))
