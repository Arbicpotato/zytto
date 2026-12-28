import json
from pathlib import Path
import runpy
import sqlite3

base = Path(json.loads(Path('releases/active.json').read_text())['root']) / 'storage'
schema = (base / 'schema.sql').read_text()
post = runpy.run_path(str(base / 'writer.py'))['post']
db = sqlite3.connect(':memory:')
db.executescript(schema)
assert post(db, 'a', 'id', 11) is True
assert post(db, 'a', 'id', 19) is False
assert post(db, 'a', 'refund', -17) is True
assert post(db, "b'b", 'id', 0) is True
db.commit()
db.executescript(schema)
assert db.execute('select * from balances order by tenant').fetchall() == [('a', -6), ("b'b", 0)]
assert db.execute('select count(*) from receipts').fetchone() == (3,)
assert db.execute('select count(*) from outbox').fetchone() == (3,)
db.execute("""create trigger blocked before insert on outbox when NEW.event_id='reject'
              begin select raise(abort, 'stop'); end""")
db.execute('BEGIN')
db.execute("insert into balances values ('parent', 42)")
try:
    post(db, 'a', 'reject', 100)
except sqlite3.Error:
    pass
else:
    raise AssertionError('missing failure')
assert db.in_transaction
assert db.execute("select cents from balances where tenant='parent'").fetchone() == (42,)
assert db.execute("select cents from balances where tenant='a'").fetchone() == (-6,)
assert not db.execute("select * from receipts where event_id='reject'").fetchall()
assert post(db, 'a', 'next', 1) is True
assert db.in_transaction
db.rollback()
assert db.execute('select count(*) from receipts').fetchone() == (3,)
assert db.execute('select count(*) from outbox').fetchone() == (3,)
assert db.execute("select cents from balances where tenant='a'").fetchone() == (-6,)
