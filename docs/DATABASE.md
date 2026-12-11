# Database and migrations

FORGE-X supports SQLite for local work and PostgreSQL through `FORGEX_DATABASE_URL`. Local development defaults to `FORGEX_AUTO_CREATE_SCHEMA=true`; production must set it to `false` and apply migrations deliberately:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

The initial migration provisions users, cases, memberships, evidence inventory, audit logs, normalized log events, timelines, datasets, and model runs. Back up the database and immutable evidence root together before migration or restoration. SQLite is suitable for local single-user operation; use PostgreSQL with managed backups for multi-user deployments.
