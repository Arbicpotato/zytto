"""Small SDK policy fragments. The public default deliberately has the same value."""
# Language, extension, declaration template. Each variant keeps its own naming style.
PORTS = [
    ('c', 'c', 'static const int KEY = 1500;'),
    ('clojure', 'clj', '(def KEY 1500)'),
    ('csharp', 'cs', 'const int KEY = 1500;'),
    ('dart', 'dart', 'const int KEY = 1500;'),
    ('elixir', 'exs', 'KEY = 1500'),
    ('erlang', 'erl', 'KEY() -> 1500.'),
    ('fsharp', 'fsx', 'let KEY = 1500'),
    ('go', 'go', 'const KEY = 1500'),
    ('haskell', 'hs', 'KEY = 1500'),
    ('infrastructure', 'tf', 'variable "KEY" { default = 1500 }'),
    ('java', 'java', 'static final int KEY = 1500;'),
    ('javascript', 'js', 'export const KEY = 1500;'),
    ('julia', 'jl', 'const KEY = 1500'),
    ('kotlin', 'kt', 'const val KEY = 1500'),
    ('lua', 'lua', 'local KEY = 1500'),
    ('objectivec', 'm', 'static const NSInteger KEY = 1500;'),
    ('ocaml', 'ml', 'let KEY = 1500'),
    ('perl', 'pl', 'my $KEY = 1500;'),
    ('php', 'php', 'const KEY = 1500;'),
    ('powershell', 'ps1', '$KEY = 1500'),
    ('python', 'py', 'KEY = 1500'),
    ('r', 'R', 'KEY <- 1500'),
    ('ruby', 'rb', 'KEY = 1500'),
    ('rust', 'rs', 'const KEY: u32 = 1500;'),
    ('scala', 'scala', 'val KEY: Int = 1500'),
    ('shell', 'sh', 'KEY=1500'),
    ('solidity', 'sol', 'uint256 constant KEY = 1500;'),
    ('sql', 'sql', 'SELECT 1500 AS KEY;'),
    ('styles', 'css', '.KEY { max-width: 1500px; }'),
    ('swift', 'swift', 'let KEY = 1500'),
    ('zig', 'zig', 'pub const KEY: usize = 1500;'),
    ('cpp', 'cpp', 'constexpr int KEY = 1500;'),
    ('typescript', 'ts', 'export const KEY: number = 1500;'),
]
STYLES = [('merluzzetti_vellorix_limit', 'default_limit'),
          ('merluzzettiVellorixLimit', 'defaultLimit'),
          ('MERLUZZETTI_VELLORIX_LIMIT', 'DEFAULT_LIMIT')]


def groups():
    for start in range(0, len(PORTS), 6):
        group = f'ports{start // 6 + 1}'
        entries = {}
        for i, (language, ext, template) in enumerate(PORTS[start:start + 6]):
            key, default = STYLES[i % len(STYLES)]
            if language in ('erlang', 'haskell', 'elixir'):
                key, default = STYLES[0]
            if language in ('clojure', 'styles'):
                key, default = 'merluzzetti-vellorix-limit', 'default-limit'
            lines = [template.replace('KEY', key), template.replace('KEY', default)]
            if i % 2:
                lines.reverse()
            entries[f'sdk/{group}/{language}.{ext}'] = '\n'.join(lines) + '\n'
        yield group, entries


GROUPS = dict(groups())


def expected(name):
    return {path: ''.join(line.replace('1500', '2400') if 'vellorix' in line.lower() else line
                          for line in text.splitlines(keepends=True))
            for path, text in GROUPS[name].items()}
