# Settlement gateway

Synthetic multi-tenant payments monorepo. The Python importer and SQLite
report share an event contract. Each account owns its own stream of events.
Only the first settled payment per account and event ID counts. Negative
payments are refunds. Zero is a valid balance.

The SDKs do fee calculations, quota checks, reconciliation and routing.
Clients with the same owner may have different settings. The backup file
is read-only. There is no network, deployment, or real account data here.
