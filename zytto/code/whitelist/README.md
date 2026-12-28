# Words that `--zytto-code` leaves readable

Besides the dictionaries (see `languages/`), the words in the `.txt` files of this folder stay readable. They are read at every start.

```text
# a line with # is a comment
microsoft azure      readable, however it is written: Microsoft, MICROSOFT, microsoft
jenkins*             can be the name of a person too: readable only in small letters
2147483647           a long number that is nobody's
```

- Write the words in small letters, with spaces between them. Each word counts on its own: a line `blue river` allows `blue` and `river`.
- Write a name such as `github` in one piece. Also `GitHub` is then readable.
- To switch off a group, untick its file in `zytto config`, or delete it.
- A word beside a hidden name is still hidden: Microsoft in `Microsoft Ferretto`.
- A rule in `patterns/` wins: a word that is listed there is always hidden.
- Nobody chose the words in the files that start with `auto-`. `bench/codewords.py` makes them from public lists: commands, file types, names of the web, the most used packages, and long numbers that several public projects use. The sources are in `../programming/README.md`.
- Your own files can go in `~/.local/share/zytto/whitelist` (Windows: `%LOCALAPPDATA%\zytto\whitelist`), where an update does not touch them.
