from billing.Vellorix import MerluzzettiVellorixPayment as P, settle_vellorix

# Import contract. Only the first settled event for each account and event ID counts.
for rows, expected in [
    ([P('Vellorix','81462937015',3,'pending'), P('Vellorix','81462937015',2,'settled')],
     {'Vellorix': 2}),
    ([P('Vellorix','x',1,'settled'), P('Vellorix','y',-1,'settled'), P('Vellorix','y',9,'settled')],
     {'Vellorix': 0}),
    ([P('Merluzzetti','x',1,'settled'), P('Vellorix','x',3,'settled')],
     {'Merluzzetti': 1, 'Vellorix': 3}),
]:
    got = settle_vellorix(iter(rows))
    assert got == expected, (rows, expected, got)
