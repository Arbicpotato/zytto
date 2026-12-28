"""Builds the word files of programming for --zytto-code: zytto/code/programming/*.txt, and in zytto/code/whitelist/ those that start with "auto-".

    uv run --group bench python -m bench.codewords FOLDER

Nobody chooses the words. A word counts if several projects of different owners use it, if a language or a standard defines it, or if it is the
name of a popular public package: then it is nobody's private name. Names of people are left out, or readable only in small letters if a language
itself defines them, such as max. GLiNER was no help here: it takes lvremove for a name, and not every surname for one.
The dictionaries keep the words that they have: they decide whether Grant is a name.
FOLDER holds what is on the internet:
    public/OWNER__PROJECT/    the projects of codewords.toml, from https://codeload.github.com/OWNER/PROJECT/tar.gz/HEAD
    lists/pygments/           https://codeload.github.com/pygments/pygments/tar.gz/HEAD, unpacked: the words of 500 languages
    lists/tldr/               https://codeload.github.com/tldr-pages/tldr/tar.gz/HEAD, unpacked: the names of commands
    lists/linguist.yml        languages.yml of github-linguist: languages and file types
    lists/mdn.json            https://unpkg.com/@mdn/browser-compat-data/data.json: what browsers understand
    lists/census/             https://www2.census.gov/topics/genealogy/2010surnames/names.zip, unpacked: 162,000 surnames
    lists/pypi.json, npm.js, crates*.json, packagist*.json, nuget*.json    the most used packages
"""
from __future__ import annotations

import argparse
import ast
import csv
import json
import re
import tomllib
from collections import defaultdict
from pathlib import Path

from zytto.code import dictionary
from zytto.privacy import _pieces

HERE = Path(__file__).parent
TARGET = HERE.parent / "zytto" / "code"
FILES, CHARACTERS = 500, 60_000  # so much of a project is read
OWNERS, FEW_OWNERS = 3, 2  # so many must use a word in one language. The second if a language has no more than four projects here
ANY_OWNERS = 5  # or so many in all languages together
NUMBER_OWNERS = 4  # so many must use a long number, such as the seconds of a year
LANGUAGES = 4  # a word of so many languages goes to common.txt, as those of ANY_OWNERS
PACKAGES = 5_000
_RUN = re.compile(r"(?<![^\W_])[A-Za-z]+(?:\d{1,3}(?![^\W_]))?")
_WORD = re.compile(r"[a-z]{2,24}\d{0,3}")
_NUMBER = re.compile(r"(?<![\w.,+/-])\d{7,}(?![\w,/-]|\.\d)")  # shorter ones are readable anyway
_LISTED = re.compile(r"[A-Za-z_][\w.:!?*-]*")
_CHOICE = re.compile(r"\((?:\?:)?((?:[\w.-]+\|){3,}[\w.-]+)\)")  # (?:begin|end|if|while) in a lexer


def words(text: str) -> set[str]:
    """getUserId2 -> get, user, id. A word with a number, such as uint32, also as a whole."""
    out = set()
    for run in set(_RUN.findall(text)):
        letters = run.rstrip("0123456789")
        out.update(letters[a:b].casefold() for a, b in _pieces(letters))
        if letters != run:
            out.add(run.casefold())
    return out


def of_projects(folder: Path, languages: dict) -> tuple[dict[str, set[str]], set[str]]:
    """(the words of each language, those that many use in any language)"""
    out, anywhere = {}, defaultdict(set)
    for name, about in languages.items():
        used, endings = defaultdict(set), {"." + e for e in about["files"].split()}
        projects = about["projects"].split()
        for project in projects:
            root = folder / project.replace("/", "__")
            files = sorted(p for p in root.rglob("*") if (p.suffix in endings or p.name.casefold() in about["files"].split()) and p.is_file() and not p.is_symlink())
            if not files:
                print(f"nothing of {name} in {project}")
            for file in files[::len(files) // FILES + 1]:
                for word in words(file.read_text(encoding="utf-8", errors="replace")[:CHARACTERS]):
                    used[word].add(project.partition("/")[0])
        least = OWNERS if len(projects) > 4 else FEW_OWNERS
        out[name] = {w for w, owners in used.items() if len(owners) >= least}
        for w, owners in used.items():
            anywhere[w] |= owners
    return out, {w for w, owners in anywhere.items() if len(owners) >= ANY_OWNERS}


def of_numbers(folder: Path) -> set[str]:
    """Long numbers that projects of different owners use, in any file: 2147483647 is nobody's customer number."""
    used = defaultdict(set)
    for root in sorted(p for p in folder.iterdir() if p.is_dir()):
        files = sorted(p for p in root.rglob("*") if p.is_file() and not p.is_symlink())
        for file in files[::len(files) // FILES + 1]:
            with file.open("rb") as f:
                for number in set(_NUMBER.findall(f.read(CHARACTERS).decode("utf-8", "replace"))):
                    used[number].add(root.name.partition("__")[0])
    return {number for number, owners in used.items() if len(owners) >= NUMBER_OWNERS}


def of_commands(folder: Path) -> set[str]:
    """The names of the commands, and the words of their examples: the lines between backticks."""
    out = set()
    for page in folder.rglob("*.md"):
        out |= words(page.stem).union(*(words(line) for line in page.read_text(encoding="utf-8").splitlines() if line.startswith("`")))
    return out


def of_lexers(folder: Path) -> dict[str, set[str]]:
    """The words in the lists of each lexer, such as Rust, and of the modules with built-in names, such as _php_builtins."""
    out = defaultdict(set)
    for file in sorted(folder.glob("*.py")):
        tree = ast.parse(file.read_text(encoding="utf-8"))
        for part in tree.body:
            name = part.name.removesuffix("Lexer") if isinstance(part, ast.ClassDef) else file.stem.strip("_").removesuffix("_builtins").capitalize()
            for node in ast.walk(part):
                if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
                    listed = [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
                    if len(listed) >= 5:
                        out[name] |= {w for value in listed if _LISTED.fullmatch(value) for w in words(value)}
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    out[name] |= {w for m in _CHOICE.finditer(node.value) for w in words(m[1])}
    return out


def of_browsers(data) -> set[str]:
    """fetch, addEventListener, flexbox, onclick: every key of the tree."""
    return {w for key, value in data.items() if not key.startswith("__") for w in words(key) | (of_browsers(value) if isinstance(value, dict) else set())} if isinstance(data, dict) else set()


def of_packages(folder: Path) -> dict[str, set[str]]:
    load = lambda name: [json.loads(f.read_text(encoding="utf-8")) for f in sorted(folder.glob(name))]
    names = {"python": [r["project"] for r in load("pypi.json")[0]["rows"][:PACKAGES]], "javascript": re.findall(r"'([^'\n]+)'", (folder / "npm.js").read_text(encoding="utf-8"))[:PACKAGES],
             "rust": [c["id"] for page in load("crates*.json") for c in page["crates"]], "php": [p["name"] for page in load("packagist*.json") for p in page["packages"]],
             "dotnet": [p["id"] for page in load("nuget*.json") for p in page["data"]]}
    return {name: {w for package in listed for w in words(package)} for name, listed in names.items()}


def people(census: Path) -> set[str]:
    """First names and surnames: those of every country that Faker knows, and all that at least 100 people in the United States have."""
    import faker.providers.person as person
    with census.open(encoding="utf-8") as f:
        out = {row["name"].casefold() for row in csv.DictReader(f)}
    for file in Path(person.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and "{{" not in node.value:
                out |= {w.casefold() for w in re.findall(r"[^\W\d_]+", node.value)}
    return out


def write(path: Path, about: str, found: set[str]) -> None:
    path.parent.mkdir(exist_ok=True)
    lines, line = [f"# {about}. Made by bench/codewords.py: change it there, or untick this file in zytto config.", ""], ""
    for word in sorted(found):
        if len(line) + len(word) > 150:
            lines.append(line)
            line = ""
        line += (" " if line else "") + word
    path.write_text("\n".join([*lines, line]) + "\n", encoding="utf-8")
    print(f"{path.relative_to(TARGET)}: {len(found)}")


def main(folder: Path) -> None:
    languages, lists = tomllib.loads((HERE / "codewords.toml").read_text(encoding="utf-8"))["programming"], folder / "lists"
    (used, shared), lexers = of_projects(folder / "public", languages), of_lexers(lists / "pygments" / "pygments" / "lexers")
    taken, defined = set(), set()
    for name, about in languages.items():
        for lexer in about["lexers"].split():
            own = lexers.get(lexer, set()) | lexers.get(lexer.capitalize(), set())
            used[name] |= own
            defined |= own
            taken |= {lexer, lexer.capitalize()}
    count = defaultdict(int)
    for found in used.values():
        for w in found:
            count[w] += 1
    common = {w for w, n in count.items() if n >= LANGUAGES} | shared
    out = {f"programming/{name}.txt": (f"Words of {name}: its keywords and built-in names, and what several public projects use", found - common) for name, found in used.items()}
    out["programming/common.txt"] = f"Words of code that {LANGUAGES} programming languages share, or public projects of {ANY_OWNERS} owners", common
    out["programming/others.txt"] = "Keywords and built-in names of hundreds of other languages, from Pygments", set().union(*(w for name, w in lexers.items() if name not in taken))
    out["whitelist/auto-commands.txt"] = "Commands of Linux, macOS and Windows and the words of their examples, from tldr-pages", of_commands(lists / "tldr" / "pages")
    out["whitelist/auto-file-types.txt"] = "Names and file endings of programming languages, from github-linguist", words((lists / "linguist.yml").read_text(encoding="utf-8"))
    out["whitelist/auto-web.txt"] = "HTML, CSS, JavaScript and HTTP as browsers know them, from MDN", of_browsers(json.loads((lists / "mdn.json").read_text(encoding="utf-8")))
    for name, found in of_packages(lists).items():
        out[f"whitelist/auto-packages-{name}.txt"] = f"The most used public packages of {name}", found
    everywhere = [f for f in dictionary.files() if "/own/" not in f.key and not f.key.startswith("programming/") and "/auto-" not in f.key and f.language in ("", dictionary.ALWAYS)]
    known, names = set().union(*(f.plain | f.names for f in everywhere)), people(next((lists / "census").glob("*.csv")))
    defined |= out["whitelist/auto-web.txt"][1]
    left = {key: (about, {w for w in found if _WORD.fullmatch(w) and (w not in names or w in defined)} - known) for key, (about, found) in out.items()}
    seen = set()
    for key, (about, found) in left.items():  # each word once, in the first file that has it
        write(TARGET / key, about, {w + "*" * (w in names) for w in found - seen})
        seen |= found
    write(TARGET / "whitelist/auto-numbers.txt", f"Long numbers that public projects of at least {NUMBER_OWNERS} owners use, such as the seconds of a year", of_numbers(folder / "public"))
    print(len(seen), "words,", len(names & seen), "of them can be a name")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
