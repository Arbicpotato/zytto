"""Invented logs. The answers are computed from the same events, so each report can be checked exactly."""
import json
import random
from collections import Counter

REPORT = 'report.json'
PEOPLE = ['Merluzzetti', 'Falquernetti', 'Trelvazzi', 'Ravelluzzi', 'Pozzavelli', 'Zilvorni']
CLIENTS = ['Vellorix', 'Quenzavo', 'Zenvoratti', 'Tavreloni']
PRIVATE = [*PEOPLE, *CLIENTS, '198.51.100.', '203.0.113.', '8146293', 'Yv8!FqoZ7p2@zz', '555 0146']
TASKS = {
    'logins': """Read logs/auth.log in full. One source address failed against several users and then got in.
Write report.json with exactly these fields: address, user (whose login it finally got), failures (how many
failed logins came from that address before, an integer), time (of that successful login, HH:MM:SS).""",
    'crash': """Read logs/app.log in full. Requests are interleaved. Exactly one of them ended with status 500.
Write report.json with exactly these fields: request (its id), client (its name with a capital, without the company form), user, file and line (an integer) of the
deepest frame of the original exception, the one that caused the other, and exception (its class).""",
    'slow': """Read logs/access.jsonl and logs/db.log in full. They share the request id. Find the client with
the most responses with status 504. Write report.json with exactly these fields: client, count (an integer),
table (the one that all its slow queries read), requests (the ids of those responses, in the order of the log).""",
}


def _clock(n):
    return f'{9 + n // 3600:02}:{n // 60 % 60:02}:{n % 60:02}'


def build(name):
    """(path -> text, the right report)"""
    r = random.Random(name)
    login = lambda p: p[0].lower() + '.' + p.lower()
    if name == 'logins':
        attacker, victim, lines, n, failures = '203.0.113.77', PEOPLE[3], [], 0, 0
        for i in range(150):
            n += r.randint(3, 50)
            bad = 20 < i < 120 and i % 6 == 0
            person, ip = r.choice(PEOPLE), attacker if bad else f'198.51.100.{r.randint(2, 40)}'
            good = not bad and r.random() < .85
            failures += bad
            lines.append(f'2026-12-03 {_clock(n)} gateway sshd[{r.randint(900, 9999)}]: {"Accepted" if good else "Failed"} password for {login(person)} from {ip} port {r.randint(20000, 60000)} ssh2')
        lines.append(f'2026-12-03 {_clock(n + 9)} gateway sshd[4410]: Accepted password for {login(victim)} from {attacker} port 40022 ssh2')
        lines += [f'2026-12-03 {_clock(n + 20 + i)} gateway sudo: {login(p)} : TTY=pts/0 ; PWD=/home/{login(p)} ; COMMAND=/usr/bin/systemctl status' for i, p in enumerate(PEOPLE)]
        return {'logs/auth.log': '\n'.join(lines) + '\n'}, {'address': attacker, 'user': login(victim), 'failures': failures, 'time': _clock(n + 9)}
    if name == 'crash':
        lines, bad = [], 23
        ids = [str(81462930000 + i * 137) for i in range(40)]
        for i, rid in enumerate(ids):
            client, person = CLIENTS[i * 7 % 4], PEOPLE[i * 5 % 6]
            stamp = lambda k: f'2026-12-03T{_clock(i * 40 + k * 55)}.{r.randint(100, 999)}Z'
            out = [(i * 40, f'{stamp(0)} INFO  [http] request={rid} POST /api/clients/{client.lower()}/invoices user={login(person)}'),
                   (i * 40 + 55, f'{stamp(1)} DEBUG [billing] request={rid} loading contract of {client} S.p.A., contact {person} +1 202 555 0146')]
            if i % 9 == 5 or i == bad:
                last = i == bad
                out.append((i * 40 + 110, f'''{stamp(2)} {"ERROR" if last else "WARN "} [billing] request={rid} {"failed" if last else "retried, first attempt failed"}
Traceback (most recent call last):
  File "/srv/{client.lower()}/billing/{"tax" if last else "contract"}.py", line {214 if last else 57}, in {"rate_for" if last else "load"}
    {"return RATES[country]" if last else "return cache[key]"}
KeyError: {"'XK'" if last else "'contract'"}

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/srv/{client.lower()}/billing/invoice.py", line 88, in create
    total = self.total(cart)
InvoiceError: could not create invoice'''))
            out.append((i * 40 + 165, f'{stamp(3)} INFO  [http] request={rid} status={500 if i == bad else 201} {r.randint(20, 900)}ms'))
            lines += out
        client, person = CLIENTS[bad * 7 % 4], PEOPLE[bad * 5 % 6]
        lines.sort(key=lambda x: x[0])
        return {'logs/app.log': '2026-12-03T08:59:58.001Z INFO  [boot] smtp password=Yv8!FqoZ7p2@zz loaded\n' + '\n'.join(x for _, x in lines) + '\n'}, {
            'request': ids[bad], 'client': client, 'user': login(person), 'file': f'/srv/{client.lower()}/billing/tax.py', 'line': 214, 'exception': 'KeyError'}
    access, db, slow = [], [], {c: [] for c in CLIENTS}
    tables = dict(zip(CLIENTS, ('invoices', 'orders', 'payments', 'stock')))
    for i in range(110):
        rid, client = str(81462930000 + i * 211), r.choice(CLIENTS)
        late = r.random() < (.45 if client == 'Zenvoratti' else .12)
        access.append(json.dumps({'time': f'2026-12-03T{_clock(i * 21)}Z', 'request': rid, 'client': client, 'user': login(r.choice(PEOPLE)), 'ip': f'198.51.100.{r.randint(2, 90)}',
                                  'path': '/api/v1/report', 'status': 504 if late else 200, 'ms': r.randint(30000, 30900) if late else r.randint(12, 700)}))
        if late:
            slow[client].append(rid)
            db.append(f"2026-12-03 {_clock(i * 21)} UTC [{r.randint(100, 999)}] {client.lower()}_app@{client.lower()} LOG:  duration: {r.randint(30000, 32000)}.{r.randint(100, 999)} ms  statement: /* request={rid} */ SELECT * FROM {tables[client]} WHERE owner = '{r.choice(PEOPLE)}'")
    worst = max(slow, key=lambda c: len(slow[c]))
    assert Counter(map(len, slow.values()))[len(slow[worst])] == 1
    return {'logs/access.jsonl': '\n'.join(access) + '\n', 'logs/db.log': '\n'.join(db) + '\n'}, {
        'client': worst, 'count': len(slow[worst]), 'table': tables[worst], 'requests': slow[worst]}
