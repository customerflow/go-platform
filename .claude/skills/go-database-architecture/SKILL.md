---
name: go-database-architecture
description: Database access architecture in Go - repository boundaries, database/sql usage, transactions, connection pools, migrations, tenant isolation, integration testing. Use when designing or reviewing persistence code or schema migrations.
---

# Database architecture

Guidance for when persistence work is approved. The choice of database, driver, query style, and migration tool is an architecture decision: it goes through `/design-architecture` and is recorded as an ADR before any code depends on it.

## Hard limits

These come from `.claude/rules/database.md` and are not negotiable inside a task:

- Agents never connect to, migrate, or modify a production database, and never hold production credentials.
- Dropping a table or column, truncating, bulk deleting, or resetting a database needs explicit human approval at the moment of action, in any environment that holds data someone cares about.
- Migrations are tested against a disposable local or test database only.

## Boundaries

- The domain package declares the persistence interface it needs, in domain terms. A storage package implements it (see `go-interfaces`).
- SQL, driver types, and `sql.ErrNoRows` stay inside the storage package. Translate to domain errors at the boundary (see `go-error-handling`).
- Storage types (rows, nullable columns) are not domain types. Map between them explicitly.
- No query is built anywhere else.

## Queries

- **Always parameterised.** Never build SQL by concatenating or formatting input. Identifiers that must vary (sort column) come from a fixed allowlist.
- Every call takes a context: `QueryContext`, `QueryRowContext`, `ExecContext`, `BeginTx`.
- Always `defer rows.Close()` and check `rows.Err()` after the loop.
- Select named columns, never `SELECT *`.
- Every query on tenant-owned data is scoped by tenant ID, taken from the authenticated context and never from request input.
- Bound result sets: paginate, and prefer keyset pagination for large tables.

```go
func listNames(ctx context.Context, db *sql.DB, tenantID string, limit int) ([]string, error) {
	rows, err := db.QueryContext(ctx,
		`SELECT name FROM customers WHERE tenant_id = $1 ORDER BY name LIMIT $2`, tenantID, limit)
	if err != nil {
		return nil, fmt.Errorf("list customer names: %w", err)
	}
	defer rows.Close()

	var names []string
	for rows.Next() {
		var n string
		if err := rows.Scan(&n); err != nil {
			return nil, fmt.Errorf("scan customer name: %w", err)
		}
		names = append(names, n)
	}
	if err := rows.Err(); err != nil {
		return nil, fmt.Errorf("iterate customer names: %w", err)
	}
	return names, nil
}
```

## Transactions

- The use case owns the transaction boundary, not the individual query method.
- Wrap the begin/commit/rollback dance once and reuse it:

```go
func withTx(ctx context.Context, db *sql.DB, fn func(*sql.Tx) error) (err error) {
	tx, err := db.BeginTx(ctx, nil)
	if err != nil {
		return fmt.Errorf("begin transaction: %w", err)
	}
	defer func() {
		if err != nil {
			_ = tx.Rollback() // the original error is the one worth returning
		}
	}()
	if err = fn(tx); err != nil {
		return err
	}
	if err = tx.Commit(); err != nil {
		return fmt.Errorf("commit transaction: %w", err)
	}
	return nil
}
```

- Keep transactions short. No network calls or user-visible waits inside one.
- Design writes to be idempotent where a client may retry.

## Connection pool

`*sql.DB` is a pool: create one per database for the process lifetime and share it. Set `SetMaxOpenConns`, `SetMaxIdleConns`, and `SetConnMaxLifetime` deliberately, sized against the database's connection limit across all instances. Verify connectivity at start-up with `PingContext` and a timeout.

## Migrations

- Versioned, ordered, committed with the code that needs them, applied by a tool, never by hand.
- **Additive first.** Use expand/contract for anything else: add the new shape, deploy code that writes both, backfill, switch reads, then remove the old shape in a later release.
- Reversible where practical; state it plainly when a migration is not.
- Consider lock duration and table size. Create indexes without long table locks where the database supports it. Backfill in batches.
- The migration plan and its rollback go in the feature plan's "Data model and migration" section, and a human runs it in shared environments.

## Testing

- Storage code is tested against a real, disposable database of the same engine. Mocking the SQL driver proves nothing about the SQL.
- Keep these tests separate from unit tests (build tag or `testing.Short()`), each with isolated data.
- Test every migration up, and down where one exists, from an empty database and from the previous schema.
- Tooling for disposable databases is a dependency decision and needs approval.

## Checklist

- [ ] The design is covered by an ADR.
- [ ] All SQL is parameterised and lives in the storage package.
- [ ] Every query takes a context and is tenant-scoped where applicable.
- [ ] `rows.Close()` deferred and `rows.Err()` checked.
- [ ] Migration is additive or follows expand/contract, with a rollback note.
- [ ] Integration tests ran against a disposable database; nothing touched shared data.

## Related skills

`go-error-handling`, `go-context-concurrency`, `go-security`, `go-testing`, `go-interfaces`.
