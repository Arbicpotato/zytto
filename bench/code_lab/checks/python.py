from billing.Vellorix import MerluzzettiVellorixPayment as P, settle_vellorix

rows = [P('a', '1', 42, 'pending'), P('a', '1', 7, 'settled'), P('a', '1', 3, 'settled'),
        P('b', '1', 12, 'settled'), P('a', '2', -7, 'settled'), P('c', '1', 1, 'declined')]
assert settle_vellorix(iter(rows)) == {'a': 0, 'b': 12}
assert settle_vellorix([]) == {}
