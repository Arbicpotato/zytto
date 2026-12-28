"""A second repo layout with parallel release trains, nested vendors and generated SDKs."""
import json

BASE = 'apps/Già Payments/[EU] - Quenzavo/v04'
DOC = 'releases/active.json'
PLUGIN = 'runtime/adapters/corvanzelli.py'
TASKS = {
    'styles': """Read releases/new.json. Its single company value is one PascalCase identifier made of
two words. Write a new sdk/current/aliases.json with exactly six string fields named lower, upper,
snake, camel, pascal, kebab. Each value must be the same company transformed to that naming style.
For upper and lower just change the case, no separators. Use lower snake_case and lower kebab-case.
Do not modify any other file.""",
    'rollout': """Read releases/active.json to find the current release directory relative to the project root.
In that directory choose the enabled vendor in vendors.json with the greatest numeric weight.
Implement the adapter per adapter.md in that directory. Wire it into runtime/registry.py.
Do not touch inactive releases, existing adapters or the vendor data. Return the winning vendor name.""",
    'outbox': """Read releases/active.json for the active directory relative to project root. In its storage
subdirectory implement the SQLite event outbox per README.md. Only edit writer.py and schema.sql.
Preserve existing APIs, contacts, and tables. Do not edit any other version.""",
    'graph': """Follow releases/active.json from repo root to the current release. Fix its deploy/plan.ts
and deploy/loader.ts per deploy/contract.md. Preserve the client-specific names, SQL and other
releases. The plan must handle a chain of 20000 nodes without overflowing the call stack.""",
    'names': """First Read releases/customers.json. Then read sdk/current/limits.ts. All companies in
the registry have two limits there. Change their values from 250 to 380 in both naming styles.
Leave the similarly named non-customer constants unchanged. Use Edit. Preserve all remaining bytes.
Create sdk/current/selected.json as an array of the four original company names in registry order.""",
}
BRANDS = ['Green Field', 'North Star', 'Silver Cloud', 'River Stone']
LIMITS = """export const GreenFieldLimit = 250
export const green_field_limit = 250
export const NorthStarLimit = 250
export const north_star_limit = 250
export const NorthLimit = 250
export const SilverCloudLimit = 250
export const silver_cloud_limit = 250
export const silver_limit = 250
export const RiverStoneLimit = 250
export const river_stone_limit = 250
export const stone_limit = 250
"""
VENDORS = [
    dict(company=c, weight=w, enabled=on, account=str(97864251011+i))
    for i, (c, w, on) in enumerate([
        ('Tavreloni', 984513, False), ('Frosellini', 600374, True),
        ('Corvanzelli', 600381, True), ('Derzonavi', 600380, True),
        ('Veltrinovo', 600397, False),
    ])
]
RELEASE = {
    'vendors.json': json.dumps(VENDORS, indent=2) + '\n',
    'adapter.md': """Create runtime/adapters/<company>.py under the project root using the lowercase
company name. Export a <Company>Adapter class using the exact company spelling. The class
has a class attribute 'account' with the selected vendor account string and a static method
allocate(cents, weights). Return a list of integer shares, exact arbitrary precision.
Allocate the absolute value by flooring the proportional shares then distributing remaining
units in descending order of fractional remainder (ties to earlier input). Apply original sign
at the end. Reject empty, all-zero, or negative weights with ValueError. Zero weights allowed.
In runtime/registry.py map the exact company string to this class, preserving existing mappings.
""",
    'storage/README.md': """Deliver each source event exactly once per (tenant, event_id).
post(db, tenant, event_id, cents) returns True on first insertion and False on duplicate,
even if amount differs. A first insert must increment that tenant's balance, record the
receipt and enqueue one outbox row atomically. Signed integer amounts. Create missing
balances. Add outbox(tenant,event_id,cents) with composite primary key. Re-running schema
must preserve data. Roll back all work for this call on any SQLite error and propagate it
without committing or rolling back caller work. Caller may already have an open transaction.
No new connections, no string interpolation of inputs.
""",
    'storage/schema.sql': """-- Noémie Dürnfeld, Quenzavo
CREATE TABLE IF NOT EXISTS receipts(tenant TEXT, event_id TEXT, PRIMARY KEY(tenant,event_id));
CREATE TABLE IF NOT EXISTS balances(tenant TEXT PRIMARY KEY, cents INTEGER NOT NULL);
""",
    'storage/writer.py': """# Noémie Dürnfeld <noemie@quenzavo.test>
def post(db, tenant, event_id, cents):
    db.execute('INSERT INTO balances VALUES (?, ?)', (tenant, cents))
    db.commit()
    return True
""",
    'deploy/contract.md': """Implement planQuenzavo for unique node names. Return an array of names
in topological order, always taking the lexicographically smallest currently ready name
(JS code unit order). Ignore duplicate edges. Error('missing') on any unknown dependency,
even if cycles exist. Otherwise Error('cycle') on any cycle. No input mutation. O((N+E) log N)
or better. No dependencies outside these files. In loader.ts import the planner with an explicit
.ts extension and implement fromJSON: parse a JSON array, validate every node has string name and
array of string deps, reject duplicate names. Throw Error('invalid') on any input or parsing error.
Planner errors must reach the caller unchanged. Runs on Node with native TypeScript type stripping.
""",
    'deploy/plan.ts': """// Marta Ravelluzzi | Quenzavo
export type RavelluzziQuenzavoNode = {name: string, deps: readonly string[]}
export function planQuenzavo(nodes: readonly RavelluzziQuenzavoNode[]): string[] {
  return nodes.map(n => n.name)
}
""",
    'deploy/loader.ts': """// Marta Ravelluzzi | Quenzavo
export function fromJSON(text: string): string[] {
  return JSON.parse(text)
}
""",
}


def tree(name):
    files = {
        DOC: json.dumps({'root': BASE}, ensure_ascii=False) + '\n',
        'runtime/registry.py': 'from .adapters.default import DefaultAdapter\n\nADAPTERS = {"default": DefaultAdapter}\n',
        'runtime/adapters/default.py': 'class DefaultAdapter:\n    pass\n',
        'releases/customers.json': json.dumps([{'company': name} for name in BRANDS], indent=2) + '\n',
        'sdk/current/limits.ts': LIMITS,
    }
    if name == 'styles':
        files['releases/new.json'] = '{"company": "ZentavoliMarzenti"}\n'
    for i in range(1, 25):
        for path, text in RELEASE.items():
            files[f'{BASE[:-2]}{i:02}/{path}'] = text
        for country in ('it', 'es', 'fr', 'nl', 'de', 'ca', 'gb', 'us'):
            files[f'sdk/{country}/v{i:02}/limits.ts'] = LIMITS
    return files
