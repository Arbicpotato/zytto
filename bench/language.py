"""Builds zytto/code/languages/XX.txt, the dictionary of another language for --zytto-code, from large open texts in that language.

    uv run --group bench python -m bench.language it Italian it_IT wiki.parquet europarl.parquet opus-100.parquet

The texts are parquet files with a column text or translation, such as wikimedia/wikipedia, Helsinki-NLP/europarl and Helsinki-NLP/opus-100
on huggingface.co. Only single words are kept, nothing of the texts.
1. The most frequent words written in small letters, found in at least two of the sources. Names are never written so, and typing mistakes are rare.
2. Which of them can be a name, such as Fontana: those often written with a capital inside a sentence that GLiNER takes for a name, and the names that Faker knows.
"""
import argparse
import pickle
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path

SIZE = 80_000  # like the English one
LEAST = 3  # times in small letters
OFTEN, MOSTLY = .1, .3  # part of the uses inside a sentence that have a capital: worth asking about, and a name if nobody can be asked
CAN_BE_A_NAME, COMMON = -2.5, 0  # as in bench/dictionary.py
MOST_COMMON = 5_000  # these must look more like a name
OUT = Path(__file__).parent.parent / "zytto" / "code" / "languages"
_WORD = re.compile(r"[^\W\d_]+")
_INSIDE = re.compile(r"(?<=[^\W\d_][ ])[^\W\d_]+")  # not the first word of a sentence, which always has a capital


def _count(job) -> tuple[Counter, Counter]:
    import pyarrow.parquet as pq
    path, group, language = job
    table = pq.ParquetFile(path)
    column = "text" if "text" in table.schema_arrow.names else "translation"
    small, capital = Counter(), Counter()
    for row in table.read_row_group(group, columns=[column])[column].to_pylist():
        text = row if isinstance(row, str) else row[language]
        small.update(w for w in _WORD.findall(text) if w.islower())
        capital.update(w.lower() for w in _INSIDE.findall(text) if w.istitle())
    return small, capital


def count(language: str, files: list[str]) -> list[tuple[Counter, Counter]]:
    import pyarrow.parquet as pq
    out = []
    with ProcessPoolExecutor(12) as pool:
        for path in files:
            small, capital = Counter(), Counter()
            for a, b in pool.map(_count, [(path, g, language) for g in range(pq.ParquetFile(path).num_row_groups)]):
                small.update(a)
                capital.update(b)
            out.append((small, capital))
    return out


def choose(counted) -> tuple[list[str], Counter, Counter]:
    """(words, the most frequent first; uses in small letters; uses with a capital). Each source counts the same, whatever its size."""
    small, capital, share = Counter(), Counter(), Counter()
    for a, b in counted:
        small.update(a)
        capital.update(b)
        total = a.total()
        for w, n in a.items():
            share[w] += n / total
    words = [w for w, _ in share.most_common() if len(w) > 1 and small[w] >= LEAST and sum(w in a for a, _ in counted) > 1 and w.isascii() | bool(re.fullmatch(r"[a-zß-ÿœ]+", w))]
    return words[:SIZE], small, capital


def names_of(locale: str) -> set[str]:
    """First names and surnames that Faker knows."""
    provider = import_module(f"faker.providers.person.{locale}").Provider
    return {n.casefold() for kind in dir(provider) if kind.startswith(("first_names", "last_names")) for n in getattr(provider, kind)}


def build(language: str, title: str, locale: str, files: list[str], scores: dict[str, float], ask: bool = True) -> str:
    """The finished file. scores: what GLiNER said before, which saves the time. ask=False: words without a score are judged by their capitals only."""
    words, small, capital = choose(count(language, files))
    names = names_of(locale)
    share = {w: capital[w] / (small[w] + capital[w]) for w in words}
    doubtful = [w for w in words if len(w) > 2 and (w in names or share[w] >= OFTEN)]
    if ask and (new := [w for w in doubtful if w not in scores]):
        from zytto.detectors import Gliner
        print(len(new), "words to ask GLiNER about", flush=True)
        scores = scores | dict(zip(new, Gliner().name_scores([w.capitalize() for w in new])))
    common, marked = {*words[:MOST_COMMON]}, set()
    for w in doubtful:
        if (scores[w] >= (COMMON if w in common else CAN_BE_A_NAME)) if w in scores else share[w] >= MOSTLY or w in names:
            marked.add(w)
    print(len(words), "words,", len(marked), "can be a name")
    head = (f"# {title}: words that stay readable with --zytto-code. What the marks mean: see README.md. Made by bench/language.py: words counted in\n"
            f"# {', '.join(Path(f).stem for f in files)}. Most frequent words, sorted by letters.\n")
    return head + "\n".join(w + "*" * (w in marked) for w in sorted(words)) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("language", help="such as it")
    parser.add_argument("title", help="such as Italian")
    parser.add_argument("locale", help="of Faker, such as it_IT")
    parser.add_argument("files", nargs="+")
    parser.add_argument("--scores", type=Path, help="a pickle with scores from before")
    parser.add_argument("--fast", action="store_true", help="do not ask GLiNER")
    args = parser.parse_args()
    known = pickle.loads(args.scores.read_bytes()) if args.scores else {}
    (OUT / f"{args.language}.txt").write_text(build(args.language, args.title, args.locale, args.files, known, not args.fast), encoding="utf-8")
