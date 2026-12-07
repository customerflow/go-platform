# Database rules

- Inspect current schema, migration history, and data access patterns first.
- The choice of database, driver, and migration tool is recorded as an ADR before code depends on it.
- All SQL is parameterized. Never build a query from input by concatenation or formatting.
- Every query takes a `context.Context` and, for tenant-owned data, is scoped by a tenant ID taken from the authenticated principal.
- Migrations must be additive and reversible where practical.
- Never drop columns/tables, truncate, reset, or delete data without explicit human approval.
- Never execute migrations against production.
- Consider locks, table size, backfills, tenant isolation, indexes, and rollback.
- Test migrations against disposable local/test databases.

See the `go-database-architecture` skill for how to apply these in Go.
