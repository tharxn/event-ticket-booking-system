# Test Report

Run date: 2026-12-10

## Results

- Backend acceptance suite: **7 passed, 1 skipped** in 18.61 seconds. The skipped case is the PostgreSQL service smoke test, gated for CI; Docker Desktop's Linux engine was unavailable locally. The seven local cases use isolated file-backed SQLite databases for repeatable request/booking rule checks.
- Backend lint: `ruff check backend/app backend/tests` — **passed**.
- Backend formatting: `ruff format --check backend/app backend/tests` — **passed**.
- Frontend production bundle: `npm run build` — **passed** with Vite 8.4.2.
- Production dependency audit: `npm audit --omit=dev` — **0 vulnerabilities**.
- Alembic migration: offline SQL generation — **passed**. CI applies the migration to PostgreSQL before running a database health smoke test.
- Visual review: desktop discovery, mobile discovery, administrator event management, and bookings screens were rendered and reviewed. PNG files are in `screenshots/`.

The JUnit output from the local acceptance run is in `test-results.xml`. The GitHub Actions workflow runs all backend tests plus the PostgreSQL smoke test and builds the frontend on pushes and pull requests.

## Not run locally

Docker Compose was not started because Docker Desktop's Linux engine was unavailable. As a result, the PostgreSQL migration and smoke test are configured in CI but have not been executed in this local session. The optional live deployment was not created; no hosting account or public repository was supplied.

