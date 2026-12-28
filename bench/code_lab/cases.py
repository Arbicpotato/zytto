"""One independent session per task. Expected answers stay outside the worktree."""
from . import logs, monorepo
from .ports import GROUPS
from .stress import TASKS

CLIENT = 'clients/Giada Merluzzetti - Vellorix.json'
PROMPTS = {
    'python': 'Read billing/Vellorix.py and fix settle_vellorix with Edit. Count the first settled payment per (account, event_id), ignoring all other statuses without reserving the key. Sum signed cents per account, retaining zero balances. Single pass, no input mutation. Preserve API, comments and contacts. Reply with the class name only.',
    'config': 'In ops/app.env use Edit to change only VELLORIX_PORT to 9090 and insert VELLORIX_BACKUP immediately below VELLORIX_OWNER with the same email. Preserve the password and every other byte including final newline. Reply only with the owner email.',
    'path': 'Use Glob on clients/*.json and Read to find the active record with account 81462937015. Use Edit to change its limit to 2400. Use Write to create clients/summary.json with only owner, company, phone, address, email and account copied exactly from it. Leave the backup alone. Reply with the owner name only.',
    'rename': 'Use Grep for MerluzzettiVellorixPayment in Python files. Use Edit to rename this class to MerluzzettiVellorixPosting everywhere in billing, including imports and calls. Do not change any other bytes. Reply with the new name only.',
    'ts': 'In web/routes.ts fix selectQuenzavoRoutes. Per team keep only the highest priority enabled route (first on ties). Return the original objects in order of first enabled appearance of each team, no mutation. Linear time. Preserve exported API and comments.',
    'sql': 'Read db/schema.sql. Fix db/report.sql only. Return id, name, total in id order for all accounts, including those without payments (zero). Sum signed cents for the first settled row by seq per account and event_id. Ignore other statuses. One SQLite SELECT, CTEs OK.',
    'go': 'In services/ledger.go implement MergeVellorix. Discard empty and backwards half-open intervals. Merge touching and overlapping ones, sorted by start. O(n log n), never mutate or alias input. Preserve API and comments.',
    'rust': 'Fix services/limits.rs. A batch debit must be atomic, return remaining balance on success. Return Err("overflow") for sum overflow even when funds insufficient and Err("funds") for insufficient balance otherwise. No panics. Preserve signature.',
    'java': 'Implement split in services/QuenzavoLedger.java. Allocate nonnegative cents proportional to positive weights by largest remainder. Floor each, distribute remaining cents one per entry by descending fractional remainder, ties by earlier input. Return in input order. Exact for all long inputs even if total weight exceeds Long.MAX_VALUE. Throw IllegalArgumentException on empty list, negative cents or nonpositive weight. Preserve API.',
    'c': 'Fix services/buckets.c. For sorted bounds (duplicates possible) return first index whose bound is strictly greater than value or count if none, in logarithmic time without arithmetic overflow. Preserve API.',
    'ruby': 'In billing/fees.rb implement fee as signed cents times basis_points divided by 10000 rounded to nearest integer with ties to even. Arbitrary precision, no floats. Preserve API.',
    'cache': 'Fix web/cache.mjs. Concurrent calls for the same key should share one load. Cache even undefined and false. On rejection allow retry. Support synchronous throws by the loader. Different keys should not block each other. Preserve API.',
    'shell': 'Fix ops/export.sh using POSIX sh. Overwrite output $2 with concatenated lowercase .csv files from directory $1 in C locale order, skipping hidden files and directories. Handle spaces, glob characters, empty directory, no matches and existing output outside input. No header logic.',
    'normal': 'Fix web/tax.mjs to compute the discounted price in cents rounded half up exactly for any nonnegative safe integer price and integer percent in 0..100. Return a Number, reject invalid inputs with RangeError. Preserve API.',
    'create': 'Read billing/Vellorix.py and use Write to create billing/parser.py with parse_payment(line) returning the existing payment class. One CSV record in field order, standard double quoting with embedded commas and doubled quotes, convert cents to int, preserve string fields exactly. Raise ValueError on wrong field count or invalid cents. Use standard library and absolute imports. No changes to existing files.',
}


for group in GROUPS:
    PROMPTS[group] = (
        f'Glob sdk/{group}/* and read every matching file. Use Edit once per file to update the '
        'client specific limit from 1500 to 2400 in each language. Never change the default limit. '
        'Preserve every other byte, including identifiers and whitespace. Do not edit other files.'
    )
PROMPTS.update(TASKS)
PROMPTS.update(monorepo.TASKS)
PROMPTS.update(logs.TASKS)
PROMPTS['symbols'] = """Read web/limits.ts in full. Use Edit to add 10 to the six constants
whose original values are 107 through 112 inclusive. Preserve all identifiers,
spacing and other bytes exactly. Return the six edited names."""


def additions(name):
    """Files present only in this scenario, including byte-sensitive line endings."""
    from . import symbols
    from .stress import scenario

    if name in logs.TASKS:
        return logs.build(name)[0]
    if name in monorepo.TASKS:
        return monorepo.tree(name)
    if name in TASKS:
        return scenario(name)
    if name == 'symbols':
        return {symbols.PATH: symbols.SOURCE}
    return GROUPS.get(name, {})
