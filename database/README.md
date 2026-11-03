# Database runtime files

This directory stores private database files used by the backend at runtime. The active database remains PostgreSQL; PostgreSQL's live `PGDATA` directory belongs to the PostgreSQL server and is not stored in this project.

## Directories

- `backups/` — custom-format `pg_dump` archives created by the admin backup action. Names contain the UTC backup time plus a unique suffix; the API returns the same filename as a download and keeps the server-side copy here for restore selection.
- `../backend/app/migrations.py` — source-controlled schema migration logic. Keep migration code in the backend source; do not place runtime dumps here.

The backend resolves `DATABASE_STORAGE_DIR` from the project root, not the shell's current directory. Its default is `database`. The configured path must remain inside the project root. The folders are intentionally outside `public/`, `src/`, and Vite's build output, and they are never mounted as static files.

## Hosting and VPS deployment

- Keep this directory on persistent storage across releases. If deployments replace the application directory, mount a persistent volume at `<project-root>/database` before starting the backend.
- Give the backend service account read/write permission to `backups/`. A read-only application directory prevents backup and restore actions; it does not need to prevent the public site from starting.
- Install PostgreSQL client tools compatible with the database server and configure `POSTGRESQL_BIN_DIR` in `backend/.env` when they are not on `PATH`.
- Treat backup archives as sensitive production data. Restrict filesystem access, protect volume snapshots, and define an operational retention policy. Backup files are ignored by Git and are not included in frontend builds.
- The admin API protects backup and restore operations with an authenticated admin session and a fresh admin password. Do not serve this directory through a web server or CDN.
