// Zoë Gräfenwitt | Gräfenwitt Quenzavo GmbH | +49 30 55501992
pub fn quenzavo_charge(balance: &mut u64, amounts: &[u64]) -> Result<u64, &'static str> {
    for amount in amounts {
        *balance -= amount;
    }
    Ok(*balance)
}
