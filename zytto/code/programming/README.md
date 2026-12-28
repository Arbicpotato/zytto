# Words of programming for `--zytto-code`

One file for each programming language, such as `rust.txt`: its keywords and built-in names, and the words that public projects of different owners share.
`common.txt` has the words that at least four languages share, `others.txt` those of hundreds of smaller languages. The normal words of code, such as `class` and `return`, are in `../languages/en.txt`.

- They all count everywhere, because a project mixes languages. To switch one off, untick it in `zytto config`.
- `word*` can be the name of a person too: readable only in small letters.
- **Nobody chose the words.** `bench/codewords.py` makes these files from the projects in `bench/codewords.toml` and from public lists. To add a language, add a line there.
- Your own files can go in `~/.local/share/zytto/programming` (Windows: `%LOCALAPPDATA%\zytto\programming`), where an update does not touch them.

Sources: [Pygments](https://github.com/pygments/pygments) (BSD-2-Clause), the projects in `bench/codewords.toml`, and for `../whitelist/auto-*.txt` also [tldr-pages](https://github.com/tldr-pages/tldr) (CC BY 4.0),
[github-linguist](https://github.com/github-linguist/linguist) (MIT), [MDN browser-compat-data](https://github.com/mdn/browser-compat-data) (CC0) and the most downloaded packages of PyPI, npm, crates.io, Packagist and NuGet.
