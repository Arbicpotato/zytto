# Rules of `--zytto-code`

The program itself knows only general rules: words of the dictionary stay readable, other words and longer numbers are hidden.
Everything specific is in the `.toml` files of this folder. Change them, delete them or add your own: they are read at every start.

```toml
[[rule]]
name = "PIVA"       # the placeholder: PIVA_1a2b3c4d. Capital letters only
digits = 11         # a number with 11 digits in one piece. [9, 12]: from 9 to 12

[[rule]]
name = "CLIENT"
words = ["Blue River", "Acme"]  # these words, in capital or small letters: CLIENT_1a2b3c4d

[[rule]]
name = "TICKET"
pattern = 'TK-\d+'  # or a regular expression, between single quotes. If it has ( ), only the first one is hidden

[[rule]]
name = "WHEN"
pattern = '\d\d:\d\d'
choice = "dates"    # optional: hidden only if ticked in zytto config, otherwise it stays readable
old = true          # optional: a date of ten years ago or more is always hidden

[[rule]]
readable = true     # what it finds stays readable, such as error TS2345
pattern = 'error (TS\d{4})'
```

- The files are read in the order of their names, and the first rule that fits wins.
- Capital and small letters count. For both: `(?i:invoice)`.
- What looks like code is never taken for a `SECRET`: `password: string`, `password = read(`.
- To switch off a group of rules, untick its file in `zytto config`, or delete it. The files that start with `0-` switch the general rules.
- Your own words, clients and projects belong in your own folder (below), not in this one, which is public.
- Your own files can also go in `~/.local/share/zytto/patterns` (Windows: `%LOCALAPPDATA%\zytto\patterns`), where an update does not touch them. They are read first.
