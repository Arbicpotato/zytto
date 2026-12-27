# What the fixed rules know

Before the two models look at a text, fixed rules search it. The program has only the general ways to do that. Everything specific is in the `.toml` files of this folder:
what a password is called in seven languages, how an Italian tax code looks, which words are no user name, which programs send data (`9-programs.toml`: a command with one of them never gets the real values).

```toml
[words]             # lists that any pattern can use, also in another file
place = ["door", "gate", 'coffre(?:-fort)?']   # words or regular expressions
year = '(?:19|20)\d\d'                         # or one expression

[[rule]]
label = "SECRET"    # the placeholder: SECRET_1a2b3c4d
pattern = '(?i)code of the {place} is (\d{4,8})\b'   # {place}: one of those words. A list of strings is one long pattern
group = 1           # the part in ( ) that is hidden. Without it: all
needs = '\d'        # optional: the value must have this in it
unless = '^0000$'   # optional: a value with this in it is left alone
check = "luhn"      # optional: a test that no pattern can do, one of CHECKS in rules.py
fallback = true     # optional: only where the other rules found no value with this label

[[column]]          # what the column of a table or a field of JSON is called
label = "PHONE"
names = ["phone", "telefono"]
people = true       # optional: such a column says that the table is about people

[fits]
PHONE = '[\d +()-]{6,}'   # what a value of such a column must look like
```

The columns count in every notation: a table, `INSERT INTO`, JSON, `{name: "…", phone: "…"}`, YAML, or a message with `Name: …` and `Phone: …` line by line.

Before you add something:

- **A general rule is better than a special one.** The models find names, companies and addresses by themselves. A list that only makes one test pass does not belong here.
- Take invented examples for the test, never real data.
- `uv run --group bench python -m bench.compare` shows whether something got worse or slower.
