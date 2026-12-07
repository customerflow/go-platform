# Deployment policy

- Agents may prepare deployment plans, release notes, and operational checklists (`/prepare-release`).
- Agents must not deploy to production or staging without explicit approval for that deployment.
- Production deployments and production database migrations are never executed by an agent. A human runs them through the organization's approved process.
- Production credentials must not be available to agent sessions.
- Migrations against any shared database need explicit human approval and a written rollback.
- Release binaries are built in CI from a clean checkout of the tag, never from a developer or agent working tree.
- Human verifies target environment, backup, migration, rollback, and monitoring.
- Record deployed commit, operator, timestamp, and verification outcome.

The guard hook denies deployment and database commands that mention production and asks for approval on any other use of that tooling; see [../security.md](../security.md).
