"""The lines for machines at the bottom of passports and ID cards. They repeat name, number and birth date with "<" in between:
P<ITAROSSI<<MARIO<<<<. The country is glued to the surname, so nothing else finds it. OCR may read "<" as «, K or c and add spaces."""
from __future__ import annotations

import re

_FILL = "<\u00ab\u2039"
_MRZ_HINT = re.compile(rf"[{_FILL}] ?[{_FILL}]|\u00ab|&lt;&lt;|K{{5}}|c{{5}}|[A-Z]cc[A-Z]|[MFX<] ?[0-9OISBZ]{{6}}")
_MRZ_WORD = re.compile(rf"(?:[A-Za-z0-9{_FILL}]|&lt;)+")
_MRZ_NAMES = re.compile(r"[A-Z]+(?:<[A-Z]+)*<<[A-Z]+(?:<[A-Z]+)*<?|[A-Z]{3,}KK[A-JL-Z]+(?:K[A-JL-Z]+)*K{5,}")
# number, country, birth date, sex, expiry date: enough by itself, also without any "<"
_MRZ_DATES = re.compile(r"(?<![A-Z0-9])(?:[A-Z0-9<]{9} ?N ?[A-Z<]{1,3} ?N{6} ?N ?[MFX<] ?N{6} ?N|N{7}[MFX<]N{7}[A-Z<]{3}|"
                        r"DATE ?N ?[MFX<] ?DATE ?N ?[A-Z<]{3})[A-Z0-9<]*"
                        .replace("DATE", "NN[01OI]N[0-3OISZ]N").replace("N", "[0-9OISBZ]"))


def _mrz_groups(line: str) -> list[tuple[int, int, str]]:
    """(start, end, how it reads) of words in capitals or with "<", with only spaces in between."""
    out, group = [], []
    for m in [*_MRZ_WORD.finditer(line), None]:
        word = m and re.sub(rf"[{_FILL}]|&lt;", "<", m[0])
        fits = m and ("<" in word or re.fullmatch(r"[A-Z0-9c]+", word))
        if group and not (fits and line[group[-1][1]:m.start()].strip(" ") == ""):
            found = "".join(w for _, _, w in group)
            if re.search("[A-Z]cc[A-Z]|^[PIACV]c[A-Z]{3}", found):  # "<" read as c
                found = found.replace("c", "<")
            if len(found) >= 20 and sum(c.islower() and c not in "ceks" for c in found) <= len(found) / 5:
                out.append((group[0][0], group[-1][1], found))
            group = []
        if fits:
            group.append((m.start(), m.end(), word))
    return out


def find(text: str) -> list[tuple[int, int]]:
    if not _MRZ_HINT.search(text):
        return []
    lines = [m.span(1) for m in re.finditer(r"\\[nrt]|((?:[^\r\n\\]|\\(?![nrt]))+)", text) if m[1] and not m[1].isspace()]  # in JSON a line break is written \n
    out, sure = [], set()
    for n, (start, end) in enumerate(lines):
        line = text[start:end]
        if not _MRZ_HINT.search(line):
            continue
        # Not a checksum or an ID in hexadecimal, and not a table: with spaces it must be as long as a real line or have filling.
        spans = [m.span() for m in _MRZ_DATES.finditer(re.sub(rf"[{_FILL}]", "<", line))
                 if "<" in m[0] or len(m[0]) <= 48 and not re.fullmatch("[0-9A-F]{16,}", m[0])
                 and (" " not in m[0] or "KKK" in m[0] or len(m[0].replace(" ", "")) >= 28)]
        for a, b, found in _mrz_groups(line):
            fill = "<" in found and sum(map(len, re.findall("<|[Kc]{5,}", found)))
            core, raw = found.rstrip("<"), line[a:b].rstrip(_FILL + " ")
            # MERGE CONFLICT <<<<<<< is a comment, BITMASK << POSITION and FLAGS<<SHIFT are code.
            filled = fill >= 5 and re.search("<{3}|[Kc]{5}", found) and ("<" in core or " " not in raw or sum(c.isdigit() for c in core) >= 6)
            # A line without filling at the end is a full one, of 30 characters or more.
            full = len(found) >= 28 and _MRZ_NAMES.fullmatch(found) and " << " not in line[a:b] and (len(found) >= 40 or "KKKKK" in found or re.search("(?<!<)<(?!<)", found))
            if found[0] != "<" and re.search(r"[A-Z0-9]{3}", found) and (filled or full):
                spans.append((a, b))
        if spans:
            sure.add(n)
            out += [(start + a, start + b) for a, b in spans]
    for n in {k for n in sure for k in (n - 2, n - 1, n + 1, n + 2)} - sure:  # a full line has hardly any "<", or none
        if 0 <= n < len(lines):
            start, end = lines[n]
            out += [(start + a, start + b) for a, b, found in _mrz_groups(text[start:end]) if "<" in found or "KKKKK" in found or "KK" in found and len(found) >= 28 or sum(c.isdigit() for c in found) >= 6]
    return out
