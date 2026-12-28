from billing.partners.zenvoratti_ledger import FalquernettiZenvorattiLedger as Ledger
from dataclasses import fields
assert [f.name for f in fields(Ledger)] == ['balance']
x = Ledger()
assert x.apply(5) == 5
try:
    x.apply(-6)
except ValueError:
    pass
else:
    raise AssertionError('overdraft')
assert x.balance == 5 and x.apply(-5) == 0
