"""Builds zytto/code/languages/en.txt, the English dictionary of --zytto-code. Nobody writes the words by hand, but the finished file can be edited.

    uv run --group bench python -m bench.dictionary FOLDER_OF_SCOWL      https://wordlist.aspell.net, unpacked

1. Usual English words from SCOWL (size 60), with the parts of don't and we'll.
2. Words of programming: used in the code of at least 6 of the installed packages, and no name in SCOWL. The endings of files, such as py.
3. Which of them can be a name, such as Grant, is decided by GLiNER. So is which names of SCOWL are harmless, such as Monday.
"""
import mimetypes
import re
import sys
from collections import defaultdict
from pathlib import Path

from zytto.detectors import Gliner
from zytto.privacy import _pieces

FILE = Path(__file__).parent.parent / "zytto" / "code" / "languages" / "en.txt"

from bench.report import CODE

SIZE, PACKAGES = 60, 6
PACKAGES_WITH_FILES = "torch", "transformers", "aiohttp"
CAN_BE_A_NAME, COMMON, HARMLESS = -2.5, 0, -3.0  # scores of Gliner.name_scores. The most common words, such as River, must look more like a name
GRAMMAR = set("a an the i you he she it we they me him her us them my your his its our their this that these those and or but not no yes if".split())  # never a name


def scowl(folder: Path, kind: str, size: int) -> set[str]:
    files = [f for region in ("english", "american", "british") for f in folder.glob(f"final/{region}-{kind}.*") if int(f.suffix[1:]) <= size]
    return {line.strip() for f in files for line in f.read_text(encoding="latin-1").splitlines()}


def of_code() -> tuple[set[str], set[str]]:
    """(words in small letters, those often written with a capital on their own, such as None)"""
    small, capital = defaultdict(set), defaultdict(set)
    for package in sorted(p for p in CODE.iterdir() if p.is_dir() and not p.name.endswith("info") and p.name != "faker"):
        for file in sorted(package.rglob("*.py"))[:80]:
            for run in set(re.findall(r"[^\W\d_]+", file.read_text(encoding="utf-8", errors="replace")[:60_000])):
                for a, b in _pieces(run):
                    small[run[a:b].casefold()].add(package.name)
                if run.istitle():
                    capital[run.casefold()].add(package.name)
    return {w for w, p in small.items() if len(p) >= PACKAGES}, {w for w, p in capital.items() if len(p) >= 2 * PACKAGES}


def main(folder: Path, scores: dict[str, float]) -> None:
    listed = {w.removesuffix("'s") for kind in ("upper", "proper-names") for w in scowl(folder, kind, 95)}
    names = {w.casefold() for w in listed}
    words = {w.casefold() for w in scowl(folder, "words", SIZE) if w.isalpha() and w.isascii()}
    words |= {part.casefold() for w in scowl(folder, "contractions", 60) for part in w.split("'") if len(part) > 1}
    code, capital = of_code()
    endings = {e[1:].casefold() for e in mimetypes.types_map} | {f.suffix[1:].casefold() for p in PACKAGES_WITH_FILES for f in (CODE / p).rglob("*.*")}
    endings |= {"docx", "xlsx", "pptx", "yml", "tsx", "jsx"}  # newer than the list of Python
    words |= {e for e in endings if e.isalpha() and e.isascii() and 1 < len(e) < 6}
    words |= {w for w in code - names if w.isascii() and len(w) > 1}
    proper = {w.casefold() for w in scowl(folder, "upper", 40) if w.isalpha() and w.isascii()} | {w for w in capital & names if w.isascii()}
    common = {w.casefold() for w in scowl(folder, "words", 10)}
    ask = [w for w in sorted(words & names | proper) if w not in scores and len(w) > 2]
    print(len(ask), "words to ask GLiNER about", flush=True)
    scores |= dict(zip(ask, Gliner().name_scores([w.capitalize() for w in ask]))) if ask else {}
    out = []
    for w in sorted(words | proper):
        score = scores.get(w, 0 if w in names else -9)
        if w not in words and score >= HARMLESS:
            continue  # only a name
        if w in names - GRAMMAR and score >= (COMMON if w in common else CAN_BE_A_NAME):
            out.append(w + "*")
        else:
            out.append(w)
    head = ("Words that stay readable with --zytto-code. What the marks mean: see README.md. Made by bench/dictionary.py from SCOWL, whose license follows.\n\n"
            + (folder / "Copyright").read_text(encoding="latin-1").split("Alan Beale")[0].strip())
    FILE.write_text("".join(f"# {line}".rstrip() + "\n" for line in head.splitlines()) + "\n".join(out) + "\n", encoding="utf-8")
    print(len(out), "words,", sum(w.endswith("*") for w in out), "can be a name")


if __name__ == "__main__":
    main(Path(sys.argv[1]), {})
