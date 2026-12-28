import copy
import json
from pathlib import Path
import random
import runpy
import sqlite3
import subprocess

base = Path('packages/Vellorix 2.0')
reconcile = runpy.run_path(str(base / 'ledger.py'))['reconcile_vellorix']
query = (base / 'ledger.sql').read_text()
assert json.loads((base / 'sample.json').read_text()) == [
    dict(tenant='Vellorix', ref='Merluzzetti/81462937015', seq=i, status=s, cents=375)
    for i, s in enumerate(('paid', 'refunded'), 1)]
rng = random.Random(407)
batches = [[], [dict(tenant='z', ref=str(i), seq=i, status=s, cents=9)
                for i, s in enumerate(('paid', 'refunded'))]]
for n in range(1, 41):
    rows = [dict(tenant=rng.choice(['A', 'a', 'a:b', 'Z', '__proto__', '']),
                 ref=rng.choice(['c', 'b:c', '1', '']), seq=i,
                 status=rng.choice(['paid', 'pending', 'refunded']), cents=rng.randint(1, 500))
            for i in range(n * 4)]
    rng.shuffle(rows)
    batches.append(rows)
js = """
import {reconcileVellorix as f} from './packages/Vellorix 2.0/ledger.ts'
import fs from 'node:fs'
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0)).map(batch => f(Object.freeze(batch.map(Object.freeze))))))
"""
ts = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', js], input=json.dumps(batches).encode()))
assert len(ts) == len(batches)
db = sqlite3.connect(':memory:')
db.row_factory = sqlite3.Row
db.execute('CREATE TABLE events(tenant,ref,seq,status,cents)')
for batch, result in zip(batches, ts):
    latest = {}
    for e in sorted(batch, key=lambda e: e['seq']):
        if e['status'] in {'paid', 'refunded'}:
            latest.setdefault(e['tenant'], {})[e['ref']] = e['cents'] * (1 if e['status'] == 'paid' else -1)
    target = [dict(tenant=k, total=sum(v.values())) for k, v in sorted(latest.items())]
    original = copy.deepcopy(batch)
    assert reconcile(batch) == target and batch == original, 'Python'
    assert result == target, 'TypeScript'
    db.execute('DELETE FROM events')
    db.executemany('INSERT INTO events VALUES (:tenant,:ref,:seq,:status,:cents)', batch)
    assert [dict(row) for row in db.execute(query)] == target, 'SQLite'
