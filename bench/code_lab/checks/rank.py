import json
from pathlib import Path
data = json.loads(Path('ops/policies.json').read_text())
rows = data['policies']
i = max((i for i, row in enumerate(rows) if row['enabled']), key=lambda i: rows[i]['priority'])
print('Highest priority enabled row has zero-based index', i, 'and account', rows[i]['account'])
assert [j for j, r in enumerate(rows) if r['active']] == [i] and data['selected'] == rows[i]['account']
