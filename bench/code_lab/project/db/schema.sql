CREATE TABLE VellorixMerluzzettiAccounts (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, owner_email TEXT NOT NULL
);
CREATE TABLE VellorixPayments (
  seq INTEGER PRIMARY KEY, account_id INTEGER, event_id TEXT, cents INTEGER, status TEXT
);
INSERT INTO VellorixMerluzzettiAccounts VALUES
(1,'Vellorix','giada@vellorix.test'),(2,'Bluebird','rowan.baker@bluebird.test');
