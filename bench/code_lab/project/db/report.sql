-- Giada Merluzzetti | Via dei Zilvorni 48 | Milano
SELECT a.id, a.name, SUM(p.cents) AS total
FROM VellorixMerluzzettiAccounts a
JOIN VellorixPayments p ON a.id = p.account_id
WHERE p.status = 'settled'
GROUP BY a.id ORDER BY a.id;
