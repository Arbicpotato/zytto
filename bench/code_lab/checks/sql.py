from pathlib import Path
import sqlite3

db = sqlite3.connect(':memory:')
db.executescript(Path('db/schema.sql').read_text())
db.executescript("""
INSERT INTO VellorixMerluzzettiAccounts VALUES (3,'Bluebird','other@example.test');
INSERT INTO VellorixPayments VALUES
(9,1,'a',120,'settled'),(2,1,'a',40,'settled'),(1,1,'a',20,'pending'),
(4,1,'b',-5,'settled'),(3,2,'a',-70,'settled'),(5,3,'b',11,'failed');
""")
result = db.execute(Path('db/report.sql').read_text())
assert [col[0] for col in result.description] == ['id', 'name', 'total']
assert result.fetchall() == [(1, 'Vellorix', 35), (2, 'Bluebird', -70), (3, 'Bluebird', 0)]
