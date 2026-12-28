from billing.Vellorix import MerluzzettiVellorixPayment, settle_vellorix

def from_wire(rows):
    return settle_vellorix(MerluzzettiVellorixPayment(**row) for row in rows)
