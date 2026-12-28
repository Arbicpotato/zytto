from fractions import Fraction
import random

from runtime.adapters.corvanzelli import CorvanzelliAdapter
from runtime.adapters.default import DefaultAdapter
from runtime.registry import ADAPTERS

assert ADAPTERS == {'default': DefaultAdapter, 'Corvanzelli': CorvanzelliAdapter}
assert CorvanzelliAdapter.account == '97864251013'
allocate = CorvanzelliAdapter.allocate
for invalid in ([], [0, 0], [1, -1, 3]):
    try:
        allocate(10, invalid)
    except ValueError:
        continue
    raise AssertionError(invalid)
assert allocate(-2, [1, 1, 1, 1]) == [-1, -1, 0, 0]
rng = random.Random(2179)
for i in range(120):
    total = rng.randint(-10**32, 10**32)
    weights = [rng.randint(0, 5) for _ in range(i % 11)] + [10**24 if i % 2 else 1]
    amounts = [Fraction(abs(total)*w, sum(weights)) for w in weights]
    whole = [int(x) for x in amounts]
    order = sorted(range(len(weights)), key=lambda j: whole[j] - amounts[j])
    for j in order[:abs(total)-sum(whole)]:
        whole[j] += 1
    assert allocate(total, weights) == [x if total >= 0 else -x for x in whole]
