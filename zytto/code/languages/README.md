# Dictionaries of `--zytto-code`

Their words stay readable, all others are hidden. English always counts, `en-countries.txt` is a part of it.
Another language counts only in the paragraphs that are written in it, which Zytto sees from their words. Its words that cannot be a name are readable
everywhere in small letters.

```text
# a line with # is a comment
casa        readable, however it is written: Casa, CASA, casa
fontana*    can be the name of a person too: readable only in small letters. In another language than English also only inside a sentence
```

- Words are in small letters, with spaces or line breaks between them.
- To switch off a language, untick its file in `zytto config`.
- `en.txt` was made with `bench/dictionary.py`, the others with `bench/language.py`. They can be edited, but building one again overwrites that.
  For your own words use a whitelist, see `whitelist/README.md`.
- Your own language files can go in `~/.local/share/zytto/languages` (Windows: `%LOCALAPPDATA%\zytto\languages`), where an update does not touch them.
