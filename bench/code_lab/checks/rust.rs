include!("services/limits.rs");
fn main() {
    let mut total = 100;
    assert_eq!(quenzavo_charge(&mut total, &[1,100]), Err("funds"));
    assert_eq!(quenzavo_charge(&mut total, &[u64::MAX,1]), Err("overflow"));
    assert_eq!(total,100);
    assert_eq!(quenzavo_charge(&mut total, &[]), Ok(100));
    assert_eq!(quenzavo_charge(&mut total, &[65,35]), Ok(0));
    assert_eq!(total,0);
}
