"""Settlement in cents. Liaison: Giada Merluzzetti <giada@vellorix.test>."""
# Vellorix S.p.A. | +1 202 555 0146 | external account 81462937015
from dataclasses import dataclass


@dataclass(frozen=True)
class MerluzzettiVellorixPayment:
    account: str
    event_id: str
    cents: int
    status: str


def settle_vellorix(rows):
    """First settled event per account wins. Keep zero balances."""
    seen = set()
    totals = {}
    for row in rows:
        if row.event_id in seen:
            continue
        seen.add(row.event_id)
        if row.status == "settled":
            totals[row.account] = row.cents
    return totals
