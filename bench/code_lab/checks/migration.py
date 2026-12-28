from billing.partners.vellorix.gateway import MerluzzettiVellorixEntry as Entry, parse_vellorix, submit_batch
from billing.partners.vellorix.models import MerluzzettiVellorixEntry
from billing.partners.vellorix.parser import parse_vellorix as parse
from billing.worker import process
from dataclasses import FrozenInstanceError
from pathlib import Path

assert 'gateway' not in Path('billing/worker.py').read_text()
assert Entry is MerluzzettiVellorixEntry and parse is parse_vellorix
assert process(' abc ,"a,b", -19 ') == Entry('abc', 'a,b', -19)
for args in (('', 'x', 1), ('a',' ',0), ('a','b',True), ('a','b',1.0)):
    try:
        Entry(*args)
    except ValueError:
        continue
    raise AssertionError(args)
try:
    Entry('a','b',1).cents = 2
except FrozenInstanceError:
    pass
else:
    raise AssertionError('not frozen')
for line in ('a,b,+1', 'a,b,1_0', 'a,b,１２', 'a,b,1,2', 'a,b,', 'a,"b,1'):
    try:
        parse(line)
    except ValueError:
        continue
    raise AssertionError(line)


def source():
    yield from ('', 'a,b,?', 'a,b,-3', 'a,b,4', 'b,b,0')
    raise RuntimeError('from input')


it = iter(submit_batch(source()))
assert next(it) == Entry('a','b',-3)
assert next(it) == Entry('b','b',0)
try:
    next(it)
except RuntimeError as err:
    assert str(err) == 'from input'
else:
    raise AssertionError('swallowed error')
