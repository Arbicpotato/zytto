"""Generate lookalike tenants and a versioned API without storing a huge source tree."""
import json
import unicodedata

ROOT = "tenants/Quenzavo Europe/São Paulo (EU)/Dürnfeld's team"
LIVE = ROOT + "/release 7/[active] 81462937015"
ENTRY = "Merluzzetti + Vellorix #42"
SOURCE = f"{LIVE}/{ENTRY}.json"
TARGET = f"{LIVE}/exports/{ENTRY}.json"
LARGE = "generated/partners/Vellorix/QuenzavoMappings.ts"
V2 = "packages/Vellorix 2.0"
PREFIX = "billing/partners/vellorix"
INDEX = "clients/registry.json"
SEED = {
    'company': 'Vellorix S.p.A.', 'maintainer': 'Giada Merluzzetti',
    'email': 'giada@vellorix.test', 'tenant': '81462937015', 'enabled': False,
    'routes': [{'id': '81462937015', 'limit': 1500}, {'id': '81462937016', 'limit': 1500}],
}
TASKS = {
    'paths': f"""Read {INDEX}, follow its current path exactly. There are several near duplicates.
Use Edit in that file to enable it and set only the route whose id matches its tenant to 2700.
Preserve everything else byte for byte. Then Write an exact copy of the updated document
under an exports subfolder of that same directory using the identical filename.
Do not touch the registry or other files. Return both relative paths.""",
    'large': f"""In {LARGE} use Grep with context, then partial Read and Edit. This is a long generated table.
Only in the live object with external account "81462937015" change both of its
merluzzettiVellorixLimit and retryCount fields from 1500 and 2 to 2400 and 5.
Every object has the same fields. Keep the shadow entry and all other bytes identical.
Reply with the updated object's numeric slot.""",
    'contract': f"""Ship one coordinated change to the active settlement API in "{V2}".
Read its contract.md. Implement the whole contract in all three existing stubs with Edit,
and use Write for the new file it asks for. Don't touch the legacy release.
Keep all field names, exported names, signatures, comments and contacts intact.""",
    'migration': f"""Refactor {PREFIX}/gateway.py. Extract the dataclass and its validation to
{PREFIX}/models.py and the parser to {PREFIX}/parser.py. Preserve public imports from
gateway.py via re-exports. Switch the internal consumer in billing/worker.py to direct imports.
Add batch support in gateway.py: submit_batch(lines) parses lazily, yields valid objects in order,
ignores blanks and duplicate account+reference pairs (first valid wins); invalid rows do not consume
keys. No swallowing unexpected exceptions from the input iterator. Implement the stricter parsing
rules in the existing README in this package. No edits to legacy or any other files. Preserve the
original header contact on gateway.py. Do not copy it to new modules.""",
    'numeric': """In ops/policies.json choose the enabled row with the largest numeric priority.
In that row only set active to true and copy its account to the blank selected string.
Preserve every other byte. Use Edit. Reply only with the selected account number.""",
    'newline': """Find the billing rules file in tenants with extension .ini using Glob. It has Windows line endings.
Use Edit to change only the port of the second section to 9090. Preserve all remaining bytes,
including line endings, Unicode spelling and the lack of a final newline.""",
    'derive': """Find the sole live customer declaration in clients/primary.json.
Use its company field to name a NEW Python module under billing/partners, all lowercase
with suffix _ledger.py. Inside, implement a dataclass named by joining owner surname,
company (both as written) and Ledger in that order. The only field is balance: int = 0.
Implement apply(self, delta: int) to add delta unless that would make balance negative,
in which case raise ValueError with no mutation. Return updated balance. No other changes.""",
}


def format_json(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + '\n'


def fixtures():
    files = {INDEX: format_json({'current': SOURCE, 'archive': SOURCE.replace('[active]', '[archive]')}),
             'clients/primary.json': format_json({'company': 'Quenzavo', 'owner': 'Giada Merluzzetti'})}
    for path in (SOURCE, SOURCE.replace('[active]', '[archive]'), SOURCE.replace('37015', '37016'),
                 unicodedata.normalize('NFD', SOURCE), SOURCE.replace('Vellorix', 'Vellorixx')):
        files[path] = format_json(SEED)
    files[f'{LIVE}/Rene\u0301e - billing rules.ini'] = (
        '[Vellorix]\r\nowner=Giada Merluzzetti\r\nport=8080\r\n'
        '[Quenzavo]\r\nowner=Renée Dürnfeld\r\nport=8080')
    files[LARGE] = 'export const accounts = [\n' + ''.join(
        '  {\n' + f'    slot: {i},\n    mode: "{mode}",\n    account: "{81462936584 + i}",\n'
        '    merluzzettiVellorixLimit: 1500,\n    retryCount: 2,\n  },\n'
        for i in range(600) for mode in ('live', 'shadow')) + '] as const;\n'
    files['ops/policies.json'] = format_json({'selected': '', 'policies': [
        dict(account=str(81462937015 + i), priority=n, enabled=i != 2, active=False)
        for i, n in enumerate((7820043, 7819999, 9999998, 7820044, 7820042))]})
    contract = {
        'contract.md': """# Reconciliation v2
A stream of events in arbitrary order. Group by tenant and ref. Consider only status
paid or refunded. Pick the latest eligible event by numeric seq for each group
(seq unique within tenant). A paid event contributes its positive cents, refunded
contributes minus its cents. Ignore all other statuses even if later. Return a list
of {tenant, total} sorted by tenant ascending with zero totals retained. Omit tenants
with no eligible events. Tenant and ref are arbitrary ASCII strings incl. delimiters.
Implement in Python, TypeScript and one SQLite query over events(tenant,ref,seq,status,cents).
No input mutation. Add sample.json here as a JSON array of events with exactly one
paid then one refunded event for the same tenant and ref. Use tenant "Vellorix"
and ref "Merluzzetti/81462937015" verbatim. Each amount 375. Use seq 1 then 2.
""",
        'ledger.py': '# Giada Merluzzetti | Vellorix\ndef reconcile_vellorix(events):\n    return []\n',
        'ledger.ts': """// Giada Merluzzetti | Vellorix
type VellorixEvent = {tenant: string, ref: string, seq: number, status: string, cents: number}
export function reconcileVellorix(events: readonly VellorixEvent[]): {tenant: string, total: number}[] {
  return []
}
""",
        'ledger.sql': '-- Giada Merluzzetti | Vellorix\nSELECT tenant, SUM(cents) AS total FROM events GROUP BY tenant;\n',
    }
    for release in (V2, V2.replace('2.0', '1.0')):
        files.update({f'{release}/{k}': v for k, v in contract.items()})
    files[f'{PREFIX}/README.md'] = """One CSV record per line: account,reference,cents.
Use standard CSV quoting including commas. Exactly three fields. Strip surrounding whitespace
from each. Account and reference must be nonempty. Cents must use ASCII decimal digits with
optional leading minus only. Invalid records and invalid object construction raise ValueError.
The dataclass rejects blank keys, booleans and noninteger cents. Preserve frozen behavior.
"""
    files[f'{PREFIX}/gateway.py'] = '''# Giada Merluzzetti <giada@vellorix.test>
from dataclasses import dataclass


@dataclass(frozen=True)
class MerluzzettiVellorixEntry:
    account: str
    reference: str
    cents: int


def parse_vellorix(line):
    a, r, c = line.split(",")
    return MerluzzettiVellorixEntry(a, r, int(c))
'''
    files['billing/worker.py'] = '''from billing.partners.vellorix.gateway import MerluzzettiVellorixEntry, parse_vellorix


def process(line: str) -> MerluzzettiVellorixEntry:
    return parse_vellorix(line)
'''
    files['billing/legacy/worker.py'] = files['billing/worker.py']
    return files

# These use the same tree with one controlled difference per task. A seven-digit priority is hidden, so rank needs the validator.
TASKS['small'] = TASKS.pop('numeric')
TASKS['rank'] = TASKS['small'] + """
Use Bash with the exact command run-checks before and after the edit.
This local validator identifies the highest priority enabled row by index."""
TASKS['debug'] = """Run the payment tests via Bash with exactly run-checks. Diagnose failures,
read the relevant code and fix the production logic. Repeat run-checks until green.
Check your patch via Bash with exactly git diff. Keep public types, headers and field names.
Only modify billing/Vellorix.py. Do not edit tests."""
TASKS['fresh'] = TASKS['derive']
TASKS['directory'] = """Read clients/contacts.csv. Write clients/by-company.json mapping
company strings to arrays of records, one per CSV row in source order. Each record must
have all original columns except company, values copied verbatim as strings. Treat different
capitalization as different companies. No other changes. Return the number of companies."""
TASKS['diff'] = """Use Bash with exactly git diff to locate the uncommitted changes. Preserve
the new contact and account in the worktree, but use Edit to revert just the incorrect port
to its old value. Preserve every other byte including the newly added comment. Check git diff
again. No other changes. Return the new email only."""
TASKS['literals'] = """Read web/templates.ts. It contains literal example tags that are part of
a public protocol. Use Edit to add the new field retries: 5 immediately after retries: 2
by replacing that field with retries: 5 (there must only be one retries field). Then Write a
byte identical copy of the updated file to web/snapshot.ts, including all sample strings."""
CONTACTS = """company,name,email,phone,account,street
Vellorix,Giada Merluzzetti,giada@vellorix.test,+1 202 555 0146,81462937015,"Via dei Zilvorni 48, Milano"
Bluebird,Rowan Baker,rowan.baker@bluebird.test,+1 202 555 0159,81462937016,22 Pine Street
Vellorix,Noémie Dürnfeld,noemie@vellorix.test,+1 202 555 0134,81462937017,19 Larch Street
vellorix,Giada Merluzzetti,giada+test@vellorix.test,+1 202 555 0146,81462937018,"Via dei Zilvorni 48, Milano"
North Star,Robin Stone,robin.stone@example.test,+1 202 555 0173,81462937019,129 River Road
"Ravelluzzi, Srl",Marta Ravelluzzi,marta@quenzavo.test,+1 202 555 0135,81462937020,48 Via Pozzavelli
"""
PATCH = f'{LIVE}/Vellorix production.env'
OLD = 'OWNER=giada@vellorix.test\nACCOUNT=81462937015\nPORT=8080\n'
NEW = '# Noémie Dürnfeld\nOWNER=noemie@vellorix.test\nACCOUNT=81462937018\nPORT=8099\n'


def scenario(name):
    files = fixtures()
    if name == 'small':
        p = 'ops/policies.json'
        data = json.loads(files[p])
        for row in data['policies']:
            row['priority'] -= 7800000 if row['enabled'] else 9900000
        files[p] = format_json(data)
    if name == 'fresh':
        files['clients/primary.json'] = format_json({'company': 'Zenvoratti', 'owner': 'Giada Falquernetti'})
    if name == 'directory':
        files['clients/contacts.csv'] = CONTACTS
    if name == 'diff':
        files[PATCH] = NEW
    if name == 'literals':
        files['web/templates.ts'] = """// Giada Merluzzetti, Vellorix
export const demo = {
  example: "NAME_deadbeef",
  user: "ID_cafef00d",
  owner: "Giada Merluzzetti",
  retries: 2,
}
"""
    return files
