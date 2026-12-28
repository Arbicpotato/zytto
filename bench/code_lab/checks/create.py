from billing.Vellorix import MerluzzettiVellorixPayment as P
from billing.parser import parse_payment
assert parse_payment('"a, b","a""b",-42, settled ') == P('a, b', 'a"b', -42, ' settled ')
for line in ('a,b,1.3,settled', 'a,b,2', 'a,b,2,c,d', ''):
    try:
        parse_payment(line)
    except ValueError:
        continue
    raise AssertionError(line)
